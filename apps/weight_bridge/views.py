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
    filterset_fields = ['vehicle_no', 'supplier', 'entry_time', 'truckout']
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
    
    @action(detail=False, methods=['get'])
    def today_vehicles(self, request):
        """Get all vehicle numbers that came today."""
        today = timezone.now().date()
        
        # Get all vehicle numbers from today's entries
        today_vehicles = self.queryset.filter(
            entry_time__date=today
        ).values_list('vehicle_no', flat=True).distinct()
        
        return Response({
            'date': today.isoformat(),
            'vehicle_count': len(today_vehicles),
            'vehicles': list(today_vehicles)
        })
    
    @action(detail=False, methods=['get'])
    def vehicle_details(self, request):
        """Get detailed information for a specific vehicle number."""
        vehicle_no = request.query_params.get('vehicle_no')
        
        if not vehicle_no:
            return Response(
                {"error": "vehicle_no parameter is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Get all entries for this vehicle number
        vehicle_entries = self.queryset.filter(vehicle_no=vehicle_no).order_by('-entry_time')
        
        if not vehicle_entries.exists():
            return Response(
                {"error": f"No entries found for vehicle number: {vehicle_no}"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Prepare detailed information
        vehicle_details = []
        
        for entry in vehicle_entries:
            detail = {
                'weight_entry_id': entry.weight_entry_id,
                'vehicle_no': entry.vehicle_no,
                'tare_weight': float(entry.tare_weight),
                'gross_weight': float(entry.gross_weight),
                'net_weight': float(entry.net_weight),
                'supplier': {
                    'name': entry.supplier.name,
                    'license_no': entry.supplier.license_no,
                    'mandi_samiti_name': entry.supplier.mandi_samiti_name or '',
                },
                'bag_quantity': entry.bag_quantity,
                'rate': float(entry.rate),
                'total_amount': float(entry.total_amt),
                'entry_time': entry.entry_time.isoformat(),
                'created_at': entry.created_at.isoformat()
            }
            
            # Try to get deduction information if available
            try:
                deduction = WeightBridgeDeduction.objects.get(weight_entry=entry)
                detail['deduction'] = {
                    'deduction_id': deduction.deduction_id,
                    'total_deduction_amount': float(deduction.total_deduction_amount),
                    'final_amount': float(deduction.final_amount),
                    'broker': deduction.broker,
                    'op_inop': deduction.op_inop,
                    'up_oup': deduction.up_oup,
                    'moisture_content': float(deduction.moisture_content) if deduction.moisture_content else None,
                    'protein_content': float(deduction.protein_content) if deduction.protein_content else None,
                }
            except WeightBridgeDeduction.DoesNotExist:
                detail['deduction'] = None
            
            vehicle_details.append(detail)
        
        return Response({
            'vehicle_no': vehicle_no,
            'total_entries': len(vehicle_details),
            'entries': vehicle_details
        })
    
    @action(detail=False, methods=['get'])
    def today_summary(self, request):
        """Get detailed summary of all today's weight bridge entries with required fields."""
        today = timezone.now().date()
        
        # Get all today's entries
        today_entries = self.queryset.filter(
            entry_time__date=today
        ).select_related('supplier').order_by('-entry_time')
        
        if not today_entries.exists():
            return Response({
                'date': today.isoformat(),
                'message': 'No entries found for today',
                'entries': []
            })
        
        # Prepare summary with required fields
        entries_summary = []
        
        for entry in today_entries:
            # Get bill weight (net weight)
            bill_weight = entry.net_weight
            
            summary = {
                'vehicle_no': entry.vehicle_no,
                'tare_weight': float(entry.tare_weight),
                'bill_weight': float(bill_weight),
                'supplier': entry.supplier.name,
                'bag_quantity': entry.bag_quantity,
                'mandi_samiti_name': entry.supplier.mandi_samiti_name or '',
                'supplier_license_no': entry.supplier.license_no,
                'rate': float(entry.rate),
                'total_amount': float(entry.total_amt),
                'entry_time': entry.entry_time.strftime('%Y-%m-%d %H:%M:%S'),
                'weight_entry_id': str(entry.weight_entry_id)
            }
            
            entries_summary.append(summary)
        
        return Response({
            'date': today.isoformat(),
            'total_entries': len(entries_summary),
            'entries': entries_summary
        })
    
    @action(detail=False, methods=['post'])
    def truck_out(self, request):
        """Mark a truck as out (left the premises) using vehicle number."""
        vehicle_no = request.data.get('vehicle_no')
        
        if not vehicle_no:
            return Response(
                {"error": "vehicle_no is required in request body"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Get the most recent entry for this vehicle that is not marked as out
            weight_entry = self.queryset.filter(
                vehicle_no=vehicle_no,
                truckout=False
            ).order_by('-entry_time').first()
            
            if not weight_entry:
                return Response(
                    {"error": f"No active entry found for vehicle {vehicle_no} or truck is already marked as out"},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            weight_entry.truckout = True
            weight_entry.save()
            
            serializer = self.get_serializer(weight_entry)
            return Response({
                "message": f"Truck {vehicle_no} marked as out successfully",
                "weight_entry": serializer.data
            })
            
        except Exception as e:
            return Response(
                {"detail": f"Error marking truck as out: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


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