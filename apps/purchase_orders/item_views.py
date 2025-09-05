from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q, Sum, Count, Avg, Prefetch
from django.db import transaction
from decimal import Decimal

from .models import OrderItem, PurchaseOrder
from apps.users.models import User
from .item_serializers import (
    OrderItemDetailSerializer,
    OrderItemCreateSerializer,
    OrderItemUpdateSerializer,
    OrderItemSummarySerializer,
    BulkOrderItemUpdateSerializer,
    OrderItemAnalyticsSerializer
)


class OrderItemViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing order items independently across all purchase orders.
    
    Provides:
    - List order items with pagination, search, and filtering
    - Create new order item
    - Retrieve order item details
    - Update order item
    - Delete order item
    - Bulk operations
    - Analytics and reporting
    """
    
    queryset = OrderItem.objects.select_related(
        'po', 'po__supplier', 'product'
    ).all()
    serializer_class = OrderItemDetailSerializer
    permission_classes = [IsAuthenticated]
    
    # Enable filtering, searching, and ordering
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = [
        'po__status', 'po__supplier', 'product', 'po__po_date'
    ]  # Filter by PO status, supplier, product, PO date
    search_fields = [
        'po__po_no', 'product__name', 'product__hsn_code', 
        'po__supplier__name', 'po__supplier__license_no'
    ]  # Search across PO, product, and supplier fields
    ordering_fields = [
        'created_at', 'quantity', 'rate', 'total_value', 'po__po_date'
    ]  # Allowed ordering fields
    ordering = ['-created_at']  # Default ordering
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action == 'create':
            return OrderItemCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return OrderItemUpdateSerializer
        elif self.action == 'list':
            return OrderItemSummarySerializer
        elif self.action == 'bulk_update':
            return BulkOrderItemUpdateSerializer
        elif self.action == 'analytics':
            return OrderItemAnalyticsSerializer
        return OrderItemDetailSerializer
    
    def create(self, request, *args, **kwargs):
        """Create a new order item with validation."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        with transaction.atomic():
            order_item = serializer.save()
            # Recalculate PO totals
            self._recalculate_po_totals(order_item.po)
        
        # Return full item data
        response_serializer = OrderItemDetailSerializer(order_item)
        return Response(
            {
                'success': True,
                'message': 'Order item created successfully',
                'data': response_serializer.data
            },
            status=status.HTTP_201_CREATED
        )
    
    def list(self, request, *args, **kwargs):
        """List order items with enhanced response format."""
        response = super().list(request, *args, **kwargs)
        
        # Add summary statistics
        queryset = self.filter_queryset(self.get_queryset())
        stats = queryset.aggregate(
            total_items=Count('order_item_id'),
            total_quantity=Sum('quantity'),
            total_value=Sum('total_value'),
            avg_rate=Avg('rate')
        )
        
        return Response({
            'success': True,
            'data': {
                'results': response.data['results'],
                'count': response.data['count'],
                'next': response.data['next'],
                'previous': response.data['previous'],
                'stats': {
                    'total_items': stats['total_items'] or 0,
                    'total_quantity': stats['total_quantity'] or Decimal('0.00'),
                    'total_value': stats['total_value'] or Decimal('0.00'),
                    'avg_rate': stats['avg_rate'] or Decimal('0.00')
                }
            }
        })
    
    def retrieve(self, request, *args, **kwargs):
        """Retrieve order item details with enhanced response."""
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response({
            'success': True,
            'data': serializer.data
        })
    
    def update(self, request, *args, **kwargs):
        """Update order item with validation."""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        
        with transaction.atomic():
            order_item = serializer.save()
            # Recalculate PO totals
            self._recalculate_po_totals(order_item.po)
        
        # Return full item data
        response_serializer = OrderItemDetailSerializer(order_item)
        return Response({
            'success': True,
            'message': 'Order item updated successfully',
            'data': response_serializer.data
        })
    
    def destroy(self, request, *args, **kwargs):
        """Delete order item with validation."""
        instance = self.get_object()
        
        # Check if PO is closed
        if instance.po.status == PurchaseOrder.Status.CLOSED:
            return Response({
                'success': False,
                'message': 'Cannot delete items from a closed purchase order'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if this is the last item in the PO
        if instance.po.order_items.count() <= 1:
            return Response({
                'success': False,
                'message': 'Cannot delete the last item from a purchase order'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        with transaction.atomic():
            po = instance.po
            product_name = instance.product.name
            instance.delete()
            # Recalculate PO totals
            self._recalculate_po_totals(po)
        
        return Response({
            'success': True,
            'message': f'Order item "{product_name}" deleted successfully'
        }, status=status.HTTP_204_NO_CONTENT)
    
    @action(detail=False, methods=['post'], url_path='bulk-update')
    def bulk_update(self, request):
        """Bulk update multiple order items."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        items_data = serializer.validated_data['items']
        updated_items = []
        errors = []
        
        with transaction.atomic():
            for item_data in items_data:
                try:
                    item_id = item_data.pop('order_item_id')
                    order_item = OrderItem.objects.select_related('po').get(
                        order_item_id=item_id
                    )
                    
                    # Check if PO is closed
                    if order_item.po.status == PurchaseOrder.Status.CLOSED:
                        errors.append({
                            'order_item_id': item_id,
                            'error': 'Cannot update items of a closed purchase order'
                        })
                        continue
                    
                    # Update item fields
                    for field, value in item_data.items():
                        setattr(order_item, field, value)
                    
                    order_item.save()
                    self._recalculate_po_totals(order_item.po)
                    updated_items.append(order_item.order_item_id)
                    
                except OrderItem.DoesNotExist:
                    errors.append({
                        'order_item_id': item_id,
                        'error': 'Order item not found'
                    })
                except Exception as e:
                    errors.append({
                        'order_item_id': item_id,
                        'error': str(e)
                    })
        
        return Response({
            'success': len(errors) == 0,
            'message': f'Updated {len(updated_items)} items successfully',
            'data': {
                'updated_items': updated_items,
                'errors': errors
            }
        })
    
    @action(detail=False, methods=['get'], url_path='analytics')
    def analytics(self, request):
        """Get analytics data for order items."""
        queryset = self.filter_queryset(self.get_queryset())
        
        # Basic aggregations
        basic_stats = queryset.aggregate(
            total_items=Count('order_item_id'),
            total_quantity=Sum('quantity'),
            total_value=Sum('total_value'),
            avg_rate=Avg('rate'),
            unique_products=Count('product', distinct=True),
            unique_suppliers=Count('po__supplier', distinct=True)
        )
        
        # By status
        by_status = {}
        for status_choice in PurchaseOrder.Status.choices:
            status_key = status_choice[0]
            count = queryset.filter(po__status=status_key).count()
            by_status[status_key] = count
        
        # Top products by quantity
        by_product = list(
            queryset.values('product__name')
            .annotate(
                total_quantity=Sum('quantity'),
                total_value=Sum('total_value'),
                items_count=Count('order_item_id')
            )
            .order_by('-total_quantity')[:10]
        )
        
        # Top suppliers by value
        by_supplier = list(
            queryset.values('po__supplier__name')
            .annotate(
                total_value=Sum('total_value'),
                total_quantity=Sum('quantity'),
                items_count=Count('order_item_id')
            )
            .order_by('-total_value')[:10]
        )
        
        analytics_data = {
            'total_items': basic_stats['total_items'] or 0,
            'total_quantity': basic_stats['total_quantity'] or Decimal('0.00'),
            'total_value': basic_stats['total_value'] or Decimal('0.00'),
            'avg_rate': basic_stats['avg_rate'] or Decimal('0.00'),
            'unique_products': basic_stats['unique_products'] or 0,
            'unique_suppliers': basic_stats['unique_suppliers'] or 0,
            'by_status': by_status,
            'by_product': by_product,
            'by_supplier': by_supplier
        }
        
        serializer = self.get_serializer(analytics_data)
        return Response({
            'success': True,
            'data': serializer.data
        })
    
    @action(detail=False, methods=['get'], url_path='by-product/(?P<product_id>[^/.]+)')
    def by_product(self, request, product_id=None):
        """Get all order items for a specific product."""
        items = self.get_queryset().filter(product__product_id=product_id)
        page = self.paginate_queryset(items)
        
        if page is not None:
            serializer = OrderItemSummarySerializer(page, many=True)
            return self.get_paginated_response({
                'success': True,
                'data': serializer.data
            })
        
        serializer = OrderItemSummarySerializer(items, many=True)
        return Response({
            'success': True,
            'data': serializer.data
        })
    
    @action(detail=False, methods=['get'], url_path='by-supplier/(?P<supplier_id>[^/.]+)')
    def by_supplier(self, request, supplier_id=None):
        """Get all order items for a specific supplier."""
        items = self.get_queryset().filter(po__supplier__supplier_id=supplier_id)
        page = self.paginate_queryset(items)
        
        if page is not None:
            serializer = OrderItemSummarySerializer(page, many=True)
            return self.get_paginated_response({
                'success': True,
                'data': serializer.data
            })
        
        serializer = OrderItemSummarySerializer(items, many=True)
        return Response({
            'success': True,
            'data': serializer.data
        })
    
    @action(detail=False, methods=['get'], url_path='pending')
    def pending_items(self, request):
        """Get all order items from open/partial purchase orders."""
        items = self.get_queryset().filter(
            po__status__in=[PurchaseOrder.Status.OPEN, PurchaseOrder.Status.PARTIAL]
        )
        page = self.paginate_queryset(items)
        
        if page is not None:
            serializer = OrderItemSummarySerializer(page, many=True)
            return self.get_paginated_response({
                'success': True,
                'data': serializer.data
            })
        
        serializer = OrderItemSummarySerializer(items, many=True)
        return Response({
            'success': True,
            'data': serializer.data
        })

    @action(detail=False, methods=['get'], url_path='grouped-by-po')
    def grouped_by_po(self, request):
        """Get order items grouped by purchase order with complete PO details."""
        from django.db.models import Sum, Count
        import logging
        
        logger = logging.getLogger(__name__)
        
        try:
            # Get all order items with related data
            queryset = self.get_queryset().select_related(
                'po', 'po__supplier', 'po__created_by', 'product'
            )
            
            logger.info(f"🔍 grouped_by_po - Initial queryset count: {queryset.count()}")
            logger.info(f"🔍 grouped_by_po - Query params: {request.query_params}")
        
            # Role-based filtering: Brokers can only see their own orders
            user = request.user
            if user.role == User.UserRole.BROKER:
                queryset = queryset.filter(po__created_by=user)
            # Admin and other roles can see all orders
            
            logger.info(f"🔍 grouped_by_po - After role filtering: {queryset.count()}")
            
            # Apply filters if provided
            supplier = request.query_params.get('supplier')
            if supplier:
                logger.info(f"🔍 grouped_by_po - Applying supplier filter: {supplier}")
                queryset = queryset.filter(po__supplier__name__icontains=supplier)
                logger.info(f"🔍 grouped_by_po - After supplier filter: {queryset.count()}")
            
            status = request.query_params.get('status')
            if status and status != 'all':
                logger.info(f"🔍 grouped_by_po - Applying status filter: {status}")
                queryset = queryset.filter(po__status=status)
                logger.info(f"🔍 grouped_by_po - After status filter: {queryset.count()}")
            
            date_from = request.query_params.get('date_from')
            if date_from:
                logger.info(f"🔍 grouped_by_po - Applying date_from filter: {date_from}")
                queryset = queryset.filter(po__po_date__gte=date_from)
                logger.info(f"🔍 grouped_by_po - After date_from filter: {queryset.count()}")
            
            date_to = request.query_params.get('date_to')
            if date_to:
                logger.info(f"🔍 grouped_by_po - Applying date_to filter: {date_to}")
                queryset = queryset.filter(po__po_date__lte=date_to)
                logger.info(f"🔍 grouped_by_po - After date_to filter: {queryset.count()}")
            
            # Apply PO number filter if provided
            po_no = request.query_params.get('po_no')
            if po_no:
                logger.info(f"🔍 grouped_by_po - Applying PO number filter: {po_no}")
                queryset = queryset.filter(po__po_no__icontains=po_no)
                logger.info(f"🔍 grouped_by_po - After PO number filter: {queryset.count()}")
            
            # Apply search filter if provided
            search = request.query_params.get('search')
            if search:
                logger.info(f"🔍 grouped_by_po - Applying search filter: {search}")
                from django.db.models import Q
                queryset = queryset.filter(
                    Q(po__po_no__icontains=search) |
                    Q(po__supplier__name__icontains=search) |
                    Q(po__supplier__license_no__icontains=search) |
                    Q(product__name__icontains=search) |
                    Q(product__hsn_code__icontains=search)
                )
                logger.info(f"🔍 grouped_by_po - After search filter: {queryset.count()}")
        
            # Group by PO and aggregate data
            grouped_data = []
            po_groups = {}
            
            logger.info(f"🔍 grouped_by_po - Starting to process {queryset.count()} items")
            
            for item in queryset:
                po_no = item.po.po_no
                if po_no not in po_groups:
                    po_groups[po_no] = {
                        'po_id': item.po.po_id,
                        'po_no': po_no,
                        'po_date': item.po.po_date,
                        'delivery_date': item.po.delivery_date,
                        'status': item.po.status,
                        'supplier': {
                            'supplier_id': item.po.supplier.supplier_id,
                            'name': item.po.supplier.name,
                            'license_no': item.po.supplier.license_no,
                            'gst_no': item.po.supplier.gst_no,
                        },
                        'total_quantity': 0,  # Will be calculated from items
                        'total_amount': 0,    # Will be calculated from items
                        'left_quantity': item.po.left_quantity,  # Current left quantity from PO
                        'created_at': item.po.created_at,
                        'updated_at': item.po.updated_at,
                        'items': []
                    }
                
                # Add item to the PO group
                po_groups[po_no]['items'].append({
                    'order_item_id': item.order_item_id,
                    'product': {
                        'product_id': item.product.product_id,
                        'name': item.product.name,
                        'hsn_code': item.product.hsn_code,
                    },
                    'quantity': item.quantity,
                    'rate': item.rate,
                    'total_value': item.total_value,
                    'created_at': item.created_at,
                    'updated_at': item.updated_at,
                })
        
            # Calculate totals for each PO group
            for po_group in po_groups.values():
                total_quantity = sum(item['quantity'] for item in po_group['items'])
                total_amount = sum(item['total_value'] for item in po_group['items'])
                po_group['total_quantity'] = total_quantity
                po_group['total_amount'] = total_amount
            
            # Convert to list and sort based on ordering parameter
            grouped_data = list(po_groups.values())
            
            # Get ordering parameter from request (default to newest PO date first)
            ordering = request.query_params.get('ordering', '-po_date')
            logger.info(f"🔍 grouped_by_po - Applying ordering: {ordering}")
            
            # Apply ordering
            if ordering == '-created_at':
                # Sort by the most recent order item creation date within each PO
                grouped_data.sort(key=lambda x: max(item['created_at'] for item in x['items']), reverse=True)
            elif ordering == 'created_at':
                # Sort by the oldest order item creation date within each PO
                grouped_data.sort(key=lambda x: min(item['created_at'] for item in x['items']), reverse=False)
            elif ordering == '-po_date':
                grouped_data.sort(key=lambda x: x['po_date'], reverse=True)
            elif ordering == 'po_date':
                grouped_data.sort(key=lambda x: x['po_date'], reverse=False)
            else:
                # Default to most recent order item creation date if ordering is not recognized
                grouped_data.sort(key=lambda x: max(item['created_at'] for item in x['items']), reverse=True)
            
            logger.info(f"🔍 grouped_by_po - Final grouped data count: {len(grouped_data)}")
            
            # Pagination
            page = self.paginate_queryset(grouped_data)
            if page is not None:
                return self.get_paginated_response({
                    'success': True,
                    'data': page
                })
            
            return Response({
                'success': True,
                'data': grouped_data
            })
            
        except Exception as e:
            logger.error(f"🔍 grouped_by_po - Error: {str(e)}")
            logger.error(f"🔍 grouped_by_po - Error type: {type(e)}")
            import traceback
            logger.error(f"🔍 grouped_by_po - Traceback: {traceback.format_exc()}")
            return Response(
                {"error": f"Internal server error: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def _recalculate_po_totals(self, purchase_order):
        """Recalculate purchase order totals based on order items."""
        totals = purchase_order.order_items.aggregate(
            total_quantity=Sum('quantity'),
            total_amount=Sum('total_value')
        )
        
        purchase_order.total_quantity = totals['total_quantity'] or Decimal('0.00')
        purchase_order.total_amount = totals['total_amount'] or Decimal('0.00')
        purchase_order.save()
    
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