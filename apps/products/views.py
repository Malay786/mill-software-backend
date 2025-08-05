from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q, Count

from .models import Product
from .serializers import (
    ProductSerializer,
    ProductDropdownSerializer,
    ProductCreateSerializer,
    ProductUpdateSerializer,
    HSNCodeSerializer
)


class ProductViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing products with full CRUD operations.
    
    Provides:
    - List products with pagination, search, and filtering
    - Create new product
    - Retrieve product details
    - Update product (full and partial)
    - Delete product
    - Search products
    - Dropdown data for forms
    - HSN codes dropdown
    """
    
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticated]
    
    # Enable filtering, searching, and ordering
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['hsn_code']  # Filter by HSN code
    search_fields = ['name', 'hsn_code']  # Search fields
    ordering_fields = ['name', 'hsn_code', 'created_at', 'updated_at']  # Allowed ordering fields
    ordering = ['name']  # Default ordering
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action == 'create':
            return ProductCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return ProductUpdateSerializer
        elif self.action == 'dropdown':
            return ProductDropdownSerializer
        elif self.action == 'hsn_codes':
            return HSNCodeSerializer
        return ProductSerializer
    
    def create(self, request, *args, **kwargs):
        """Create a new product with validation."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        product = serializer.save()
        
        # Return full product data
        response_serializer = ProductSerializer(product)
        return Response(
            {
                'success': True,
                'message': 'Product created successfully',
                'data': response_serializer.data
            },
            status=status.HTTP_201_CREATED
        )
    
    def list(self, request, *args, **kwargs):
        """List products with enhanced response format."""
        response = super().list(request, *args, **kwargs)
        
        return Response({
            'success': True,
            'data': response.data
        })
    
    def retrieve(self, request, *args, **kwargs):
        """Retrieve product details with enhanced response."""
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response({
            'success': True,
            'data': serializer.data
        })
    
    def update(self, request, *args, **kwargs):
        """Update product with validation."""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        product = serializer.save()
        
        # Return full product data
        response_serializer = ProductSerializer(product)
        return Response({
            'success': True,
            'message': 'Product updated successfully',
            'data': response_serializer.data
        })
    
    def destroy(self, request, *args, **kwargs):
        """Delete product."""
        instance = self.get_object()
        product_name = instance.name
        instance.delete()
        
        return Response({
            'success': True,
            'message': f'Product "{product_name}" deleted successfully'
        }, status=status.HTTP_204_NO_CONTENT)
    
    @action(detail=False, methods=['get'], url_path='dropdown')
    def dropdown(self, request):
        """Get products data for dropdown/select options."""
        products = self.get_queryset().order_by('name')
        serializer = self.get_serializer(products, many=True)
        
        return Response({
            'success': True,
            'data': serializer.data
        })
    
    @action(detail=False, methods=['get'], url_path='hsn-codes')
    def hsn_codes(self, request):
        """Get unique HSN codes for dropdown with product counts."""
        hsn_codes = (
            Product.objects
            .values('hsn_code')
            .annotate(count=Count('hsn_code'))
            .order_by('hsn_code')
        )
        
        serializer = self.get_serializer(hsn_codes, many=True)
        
        return Response({
            'success': True,
            'data': serializer.data
        })
    
    @action(detail=False, methods=['get'], url_path='search')
    def search_products(self, request):
        """Advanced search for products."""
        query = request.query_params.get('q', '')
        
        if not query:
            return Response({
                'success': False,
                'message': 'Search query parameter "q" is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Search across multiple fields
        products = self.get_queryset().filter(
            Q(name__icontains=query) |
            Q(hsn_code__icontains=query)
        ).distinct()
        
        # Apply pagination
        page = self.paginate_queryset(products)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response({
                'success': True,
                'data': serializer.data,
                'query': query
            })
        
        serializer = self.get_serializer(products, many=True)
        return Response({
            'success': True,
            'data': serializer.data,
            'query': query,
            'count': products.count()
        })
    
    @action(detail=True, methods=['get'], url_path='orders')
    def get_product_orders(self, request, pk=None):
        """Get purchase orders for a specific product (placeholder for future implementation)."""
        product = self.get_object()
        
        # TODO: Implement when order items relationships are queried
        return Response({
            'success': True,
            'message': 'Product orders endpoint will show related purchase orders',
            'data': {
                'product_id': product.product_id,
                'product_name': product.name,
                'orders': []  # Placeholder for order items
            }
        })
    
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