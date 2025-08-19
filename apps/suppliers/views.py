from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q

from .models import Supplier
from .serializers import (
    SupplierSerializer,
    SupplierDropdownSerializer,
    SupplierCreateSerializer,
    SupplierUpdateSerializer,
    SupplierNameByGSTSerializer
)


class SupplierViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing suppliers with full CRUD operations.
    
    Provides:
    - List suppliers with pagination, search, and filtering
    - Create new supplier
    - Retrieve supplier details
    - Update supplier (full and partial)
    - Delete supplier (soft delete)
    - Search suppliers
    - Dropdown data for forms
    """
    
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer
    permission_classes = [IsAuthenticated]
    
    # Enable filtering, searching, and ordering
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['mandi_samiti_name']  # Filter by mandi samiti
    search_fields = ['name', 'license_no', 'gst_no', 'mandi_samiti_name', 'phone']  # Search fields
    ordering_fields = ['name', 'created_at', 'updated_at']  # Allowed ordering fields
    ordering = ['name']  # Default ordering
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action == 'create':
            return SupplierCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return SupplierUpdateSerializer
        elif self.action == 'dropdown':
            return SupplierDropdownSerializer
        elif self.action == 'get_supplier_name_by_gst':
            return SupplierNameByGSTSerializer
        return SupplierSerializer
    
    def create(self, request, *args, **kwargs):
        """Create a new supplier with validation."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        supplier = serializer.save()
        
        # Return full supplier data
        response_serializer = SupplierSerializer(supplier)
        return Response(
            {
                'success': True,
                'message': 'Supplier created successfully',
                'data': response_serializer.data
            },
            status=status.HTTP_201_CREATED
        )
    
    def list(self, request, *args, **kwargs):
        """List suppliers with enhanced response format."""
        response = super().list(request, *args, **kwargs)
        
        return Response({
            'success': True,
            'data': response.data
        })
    
    def retrieve(self, request, *args, **kwargs):
        """Retrieve supplier details with enhanced response."""
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response({
            'success': True,
            'data': serializer.data
        })
    
    def update(self, request, *args, **kwargs):
        """Update supplier with validation."""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        supplier = serializer.save()
        
        # Return full supplier data
        response_serializer = SupplierSerializer(supplier)
        return Response({
            'success': True,
            'message': 'Supplier updated successfully',
            'data': response_serializer.data
        })
    
    def destroy(self, request, *args, **kwargs):
        """Delete supplier (currently hard delete, can be changed to soft delete)."""
        instance = self.get_object()
        supplier_name = instance.name
        instance.delete()
        
        return Response({
            'success': True,
            'message': f'Supplier "{supplier_name}" deleted successfully'
        }, status=status.HTTP_204_NO_CONTENT)
    
    @action(detail=False, methods=['get'], url_path='dropdown')
    def dropdown(self, request):
        """Get suppliers data for dropdown/select options."""
        suppliers = self.get_queryset().order_by('name')
        serializer = self.get_serializer(suppliers, many=True)
        
        return Response({
            'success': True,
            'data': serializer.data
        })
    
    @action(detail=False, methods=['get'], url_path='search')
    def search_suppliers(self, request):
        """Advanced search for suppliers."""
        query = request.query_params.get('q', '')
        
        if not query:
            return Response({
                'success': False,
                'message': 'Search query parameter "q" is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Search across multiple fields
        suppliers = self.get_queryset().filter(
            Q(name__icontains=query) |
            Q(license_no__icontains=query) |
            Q(gst_no__icontains=query) |
            Q(mandi_samiti_name__icontains=query) |
            Q(phone__icontains=query)
        ).distinct()
        
        # Apply pagination
        page = self.paginate_queryset(suppliers)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response({
                'success': True,
                'data': serializer.data,
                'query': query
            })
        
        serializer = self.get_serializer(suppliers, many=True)
        return Response({
            'success': True,
            'data': serializer.data,
            'query': query,
            'count': suppliers.count()
        })
    
    @action(detail=True, methods=['get'], url_path='purchase-orders')
    def get_purchase_orders(self, request, pk=None):
        """Get purchase orders for a specific supplier (placeholder for future implementation)."""
        supplier = self.get_object()
        
        # TODO: Implement when purchase orders are created
        return Response({
            'success': True,
            'message': 'Purchase orders endpoint will be implemented when PO module is ready',
            'data': {
                'supplier_id': supplier.supplier_id,
                'supplier_name': supplier.name,
                'purchase_orders': []  # Placeholder
            }
        })
    
    @action(detail=False, methods=['get'], url_path='gst-name')
    def get_supplier_name_by_gst(self, request):
        """Get supplier name by GST number."""
        gst_no = request.query_params.get('gst_no')
        
        if not gst_no:
            return Response({
                'success': False,
                'message': 'GST number parameter "gst_no" is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            supplier = Supplier.objects.get(gst_no=gst_no)
            serializer = SupplierNameByGSTSerializer(supplier)
            return Response({
                'success': True,
                'data': serializer.data
            })
        except Supplier.DoesNotExist:
            return Response({
                'success': False,
                'message': f'Supplier with GST number "{gst_no}" not found'
            }, status=status.HTTP_404_NOT_FOUND)
    
    def handle_exception(self, exc):
        """Custom exception handling."""
        response = super().handle_exception(exc)
        
        if response is not None:
            custom_response_data = {
                'success': False,
                'error': {
                    'message': 'An error occurred',
                    'details': response.data
                }
            }
            response.data = custom_response_data
        
        return response