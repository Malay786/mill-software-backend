from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q, Sum, Count
from django.utils import timezone
from datetime import datetime, timedelta

from .models import (
    WeightBridgeEntry,
    DeductionConfig,
    WeightBridgeDeduction
)
from .serializers import (
    WeightBridgeEntrySerializer,
    DeductionConfigSerializer,
    WeightBridgeDeductionSerializer,
    DeductionCreateSerializer,
    DeductionSummarySerializer
)


class WeightBridgeEntryViewSet(viewsets.ModelViewSet):
    """ViewSet for weight bridge entries."""
    
    queryset = WeightBridgeEntry.objects.all()
    serializer_class = WeightBridgeEntrySerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['vehicle_no', 'supplier', 'entry_time']
    search_fields = ['vehicle_no', 'supplier__name']
    ordering_fields = ['entry_time', 'net_weight', 'total_amt']
    ordering = ['-entry_time']
    
    @action(detail=True, methods=['get'])
    def deduction(self, request, pk=None):
        """Get deduction details for a weight bridge entry."""
        try:
            weight_entry = self.get_object()
            deduction = WeightBridgeDeduction.objects.get(weight_entry=weight_entry)
            serializer = DeductionSummarySerializer(deduction)
            return Response(serializer.data)
        except WeightBridgeDeduction.DoesNotExist:
            return Response(
                {"detail": "No deduction found for this weight entry"},
                status=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=False, methods=['get'])
    def without_deductions(self, request):
        """Get weight bridge entries that don't have deductions yet."""
        entries_with_deductions = WeightBridgeDeduction.objects.values_list('weight_entry_id', flat=True)
        queryset = self.queryset.exclude(weight_entry_id__in=entries_with_deductions)
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class DeductionConfigViewSet(viewsets.ModelViewSet):
    """ViewSet for deduction configuration."""
    
    queryset = DeductionConfig.objects.all()
    serializer_class = DeductionConfigSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['bardana_type', 'broker', 'op_inop', 'up_oup', 'is_active']
    ordering_fields = ['bardana_type', 'broker', 'dalali_factor']
    ordering = ['bardana_type', 'broker']
    
    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get only active deduction configurations."""
        queryset = self.queryset.filter(is_active=True)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def toggle_active(self, request, pk=None):
        """Toggle the active status of a deduction configuration."""
        config = self.get_object()
        config.is_active = not config.is_active
        config.save()
        serializer = self.get_serializer(config)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def by_broker(self, request):
        """Get configurations grouped by broker."""
        broker = request.query_params.get('broker')
        
        if broker:
            queryset = self.queryset.filter(broker=broker)
        else:
            queryset = self.queryset
        
        broker_summary = queryset.values('broker').annotate(
            config_count=Count('config_id'),
            active_count=Count('config_id', filter=Q(is_active=True))
        ).order_by('broker')
        
        return Response(broker_summary)


class WeightBridgeDeductionViewSet(viewsets.ModelViewSet):
    """ViewSet for weight bridge deductions."""
    
    queryset = WeightBridgeDeduction.objects.all()
    serializer_class = WeightBridgeDeductionSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['weight_entry__vehicle_no', 'weight_entry__supplier', 'broker', 'op_inop', 'up_oup', 'created_at']
    search_fields = ['weight_entry__vehicle_no', 'weight_entry__supplier__name']
    ordering_fields = ['created_at', 'total_deduction_amount', 'final_amount']
    ordering = ['-created_at']
    
    def get_serializer_class(self):
        """Return appropriate serializer class based on action."""
        if self.action == 'create':
            return DeductionCreateSerializer
        elif self.action in ['list', 'retrieve']:
            return DeductionSummarySerializer
        return WeightBridgeDeductionSerializer
    
    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Get deduction summary statistics."""
        # Get date range from query params
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        
        queryset = self.queryset
        
        if start_date:
            try:
                start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
                queryset = queryset.filter(created_at__date__gte=start_date)
            except ValueError:
                return Response(
                    {"error": "Invalid start_date format. Use YYYY-MM-DD"},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        if end_date:
            try:
                end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
                queryset = queryset.filter(created_at__date__lte=end_date)
            except ValueError:
                return Response(
                    {"error": "Invalid end_date format. Use YYYY-MM-DD"},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        # Calculate summary statistics
        summary = queryset.aggregate(
            total_entries=Count('deduction_id'),
            total_deduction_amount=Sum('total_deduction_amount'),
            total_moisture_deduction=Sum('moisture_deduction_amount'),
            total_bardana_deduction=Sum('bardana_deduction_amount'),
            total_dalali_amount=Sum('dalali_amount'),
            total_labour_amount=Sum('labour_amount'),
            total_tds_amount=Sum('tds_amount'),
            total_cd1_amount=Sum('cd1_percentage_amount'),
            total_bags=Sum('total_bags'),
            total_jute_bags=Sum('jute_bags_count'),
            total_plastic_bags=Sum('plastic_bags_count'),
            total_final_amount=Sum('final_amount')
        )
        
        # Get average moisture content
        moisture_stats = queryset.filter(
            moisture_content__isnull=False
        ).aggregate(
            avg_moisture=Sum('moisture_content') / Count('moisture_content')
        )
        
        summary.update(moisture_stats)
        
        return Response(summary)
    
    @action(detail=False, methods=['get'])
    def by_supplier(self, request):
        """Get deductions grouped by supplier."""
        supplier_id = request.query_params.get('supplier_id')
        
        if supplier_id:
            queryset = self.queryset.filter(weight_entry__supplier_id=supplier_id)
        else:
            queryset = self.queryset
        
        # Group by supplier
        supplier_summary = queryset.values(
            'weight_entry__supplier__name',
            'weight_entry__supplier__supplier_id'
        ).annotate(
            total_entries=Count('deduction_id'),
            total_deduction_amount=Sum('total_deduction_amount'),
            total_final_amount=Sum('final_amount'),
            total_bags=Sum('total_bags')
        ).order_by('-total_deduction_amount')
        
        return Response(supplier_summary)
    
    @action(detail=False, methods=['get'])
    def by_broker(self, request):
        """Get deductions grouped by broker."""
        broker = request.query_params.get('broker')
        
        if broker:
            queryset = self.queryset.filter(broker=broker)
        else:
            queryset = self.queryset
        
        # Group by broker
        broker_summary = queryset.values('broker').annotate(
            total_entries=Count('deduction_id'),
            total_deduction_amount=Sum('total_deduction_amount'),
            total_dalali_amount=Sum('dalali_amount'),
            total_labour_amount=Sum('labour_amount'),
            total_tds_amount=Sum('tds_amount'),
            total_cd1_amount=Sum('cd1_percentage_amount'),
            total_final_amount=Sum('final_amount')
        ).order_by('broker')
        
        return Response(broker_summary)
    
    @action(detail=False, methods=['get'])
    def by_date_range(self, request):
        """Get deductions for a specific date range."""
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        
        if not start_date or not end_date:
            return Response(
                {"error": "Both start_date and end_date are required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        except ValueError:
            return Response(
                {"error": "Invalid date format. Use YYYY-MM-DD"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        queryset = self.queryset.filter(
            created_at__date__range=[start_date, end_date]
        )
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def recalculate(self, request, pk=None):
        """Recalculate deductions for a specific entry."""
        deduction = self.get_object()
        deduction.calculate_deductions()
        deduction.save()
        
        serializer = self.get_serializer(deduction)
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'])
    def bulk_recalculate(self, request):
        """Recalculate deductions for multiple entries."""
        deduction_ids = request.data.get('deduction_ids', [])
        
        if not deduction_ids:
            return Response(
                {"error": "deduction_ids is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        updated_count = 0
        for deduction_id in deduction_ids:
            try:
                deduction = WeightBridgeDeduction.objects.get(deduction_id=deduction_id)
                deduction.calculate_deductions()
                deduction.save()
                updated_count += 1
            except WeightBridgeDeduction.DoesNotExist:
                continue
        
        return Response({
            "message": f"Successfully recalculated {updated_count} deductions",
            "updated_count": updated_count
        }) 