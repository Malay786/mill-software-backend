from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, BasePermission
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q, Sum, Count, Prefetch
from django.db import transaction
from django.utils import timezone
from decimal import Decimal
from django.shortcuts import get_object_or_404

from .models import PurchaseOrder, OrderItem
from apps.users.models import User
from .serializers import (
    PurchaseOrderSerializer,
    PurchaseOrderCreateSerializer,
    PurchaseOrderUpdateSerializer,
    PurchaseOrderStatusSerializer,
    PurchaseOrderSummarySerializer,
    OrderItemSerializer,
    OrderItemCreateSerializer,

    SupplierNotificationSerializer
)
from .invoice_service import PurchaseOrderInvoiceGenerator


class IsAdminUser(BasePermission):
    """Custom permission to only allow admin users."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == 'ADMIN')


class PurchaseOrderViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing purchase orders with full CRUD operations.
    
    Provides:
    - List POs with pagination, search, and filtering
    - Create new PO with nested order items
    - Retrieve PO details with items
    - Update PO (full and partial)
    - Delete PO
    - Manage PO status
    - Send PO to supplier
    - Manage nested order items
    """
    
    queryset = PurchaseOrder.objects.select_related('supplier', 'created_by').prefetch_related(
        Prefetch('order_items', queryset=OrderItem.objects.select_related('product'))
    )
    serializer_class = PurchaseOrderSerializer
    permission_classes = [IsAuthenticated]
    
    # Enable filtering, searching, and ordering
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'supplier', 'po_date']  # Filter fields
    search_fields = ['po_no', 'supplier__name', 'supplier__license_no']  # Search fields
    ordering_fields = ['po_date', 'delivery_date', 'created_at', 'total_amount']  # Ordering fields
    ordering = ['-po_date']  # Default ordering
    
    def get_queryset(self):
        """Filter queryset based on user role."""
        queryset = super().get_queryset()
        
        # Role-based filtering: Brokers can only see their own orders
        user = self.request.user
        if user.role == User.UserRole.BROKER:
            queryset = queryset.filter(created_by=user)
        # Admin and other roles can see all orders
        
        return queryset
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action == 'create':
            return PurchaseOrderCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return PurchaseOrderUpdateSerializer
        elif self.action == 'update_status':
            return PurchaseOrderStatusSerializer
        elif self.action == 'list':
            return PurchaseOrderSummarySerializer
        elif self.action == 'send_to_supplier':
            return SupplierNotificationSerializer
        return PurchaseOrderSerializer
    
    def create(self, request, *args, **kwargs):
        """Create a new purchase order with nested order items."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        purchase_order = serializer.save()
        
        # Return full PO data
        response_serializer = PurchaseOrderSerializer(purchase_order)
        return Response(
            {
                'success': True,
                'message': 'Purchase order created successfully',
                'data': response_serializer.data
            },
            status=status.HTTP_201_CREATED
        )
    
    def list(self, request, *args, **kwargs):
        """List purchase orders with enhanced response format."""
        response = super().list(request, *args, **kwargs)
        
        # Add summary statistics
        queryset = self.filter_queryset(self.get_queryset())
        stats = {
            'total_pos': queryset.count(),
            'open_pos': queryset.filter(status=PurchaseOrder.Status.OPEN).count(),
            'partial_pos': queryset.filter(status=PurchaseOrder.Status.PARTIAL).count(),
            'closed_pos': queryset.filter(status=PurchaseOrder.Status.CLOSED).count(),
            'total_amount': queryset.aggregate(
                total=Sum('total_amount')
            )['total'] or Decimal('0.00')
        }
        
        return Response({
            'success': True,
            'data': {
                'results': response.data['results'],
                'count': response.data['count'],
                'next': response.data['next'],
                'previous': response.data['previous'],
                'stats': stats
            }
        })
    
    def retrieve(self, request, *args, **kwargs):
        """Retrieve purchase order details with enhanced response."""
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response({
            'success': True,
            'data': serializer.data
        })
    
    def update(self, request, *args, **kwargs):
        """Update purchase order with validation."""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        purchase_order = serializer.save()
        
        # Return full PO data
        response_serializer = PurchaseOrderSerializer(purchase_order)
        return Response({
            'success': True,
            'message': 'Purchase order updated successfully',
            'data': response_serializer.data
        })
    
    def destroy(self, request, *args, **kwargs):
        """Delete purchase order."""
        instance = self.get_object()
        po_no = instance.po_no
        instance.delete()
        
        return Response({
            'success': True,
            'message': f'Purchase order "{po_no}" deleted successfully'
        }, status=status.HTTP_204_NO_CONTENT)
    
    @action(detail=True, methods=['patch', 'put'], url_path='status')
    def update_status(self, request, pk=None):
        """Update purchase order status - admin or accountant only."""
        # Check if user is admin or accountant
        if request.user.role not in ['ADMIN', 'ACCOUNTANT']:
            return Response(
                {"error": "Only admins and accountants can update purchase order status"}, 
                status=status.HTTP_403_FORBIDDEN
            )
        
        purchase_order = self.get_object()
        serializer = self.get_serializer(purchase_order, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        return Response({
            'success': True,
            'message': f'Purchase order status updated to {purchase_order.status}',
            'data': {
                'po_id': purchase_order.po_id,
                'po_no': purchase_order.po_no,
                'status': purchase_order.status
            }
        })
    
    @action(detail=True, methods=['patch'], url_path='complete')
    def complete_po(self, request, pk=None):
        """Complete purchase order - admin or accountant only."""
        # Check if user is admin or accountant
        if request.user.role not in ['ADMIN', 'ACCOUNTANT']:
            return Response(
                {"error": "Only admins and accountants can complete purchase orders"}, 
                status=status.HTTP_403_FORBIDDEN
            )
        
        purchase_order = self.get_object()
        
        # Update status to COMPLETE
        purchase_order.status = PurchaseOrder.Status.CLOSED
        purchase_order.save()
        
        return Response({
            'success': True,
            'message': f'Purchase order {purchase_order.po_no} marked as complete',
            'data': {
                'po_id': purchase_order.po_id,
                'po_no': purchase_order.po_no,
                'status': purchase_order.status
            }
        })
    
    @action(detail=True, methods=['get'], url_path='status-info')
    def get_status(self, request, pk=None):
        """Get purchase order status and quantities."""
        purchase_order = self.get_object()
        
        # Calculate delivered quantities (placeholder - would come from weight bridge data)
        delivered_quantity = Decimal('0.00')  # TODO: Calculate from actual deliveries
        pending_quantity = purchase_order.total_quantity - delivered_quantity
        
        return Response({
            'success': True,
            'data': {
                'po_id': purchase_order.po_id,
                'po_no': purchase_order.po_no,
                'status': purchase_order.status,
                'total_quantity': purchase_order.total_quantity,
                'delivered_quantity': delivered_quantity,
                'pending_quantity': pending_quantity,
                'total_amount': purchase_order.total_amount
            }
        })
    
    @action(detail=True, methods=['post'], url_path='send-to-supplier')
    def send_to_supplier(self, request, pk=None):
        """Send purchase order details to supplier."""
        purchase_order = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # TODO: Implement actual email/SMS sending logic
        notification_data = serializer.validated_data
        
        return Response({
            'success': True,
            'message': f'Purchase order {purchase_order.po_no} sent to supplier {purchase_order.supplier.name}',
            'data': {
                'po_no': purchase_order.po_no,
                'supplier': purchase_order.supplier.name,
                'notification_method': 'email' if notification_data.get('email') else 'phone',
                'sent_at': timezone.now().isoformat()
            }
        })
    
    # Order Items Management
    @action(detail=True, methods=['get'], url_path='items')
    def get_items(self, request, pk=None):
        """Get all items for a purchase order."""
        purchase_order = self.get_object()
        items = purchase_order.order_items.select_related('product').all()
        serializer = OrderItemSerializer(items, many=True)
        
        return Response({
            'success': True,
            'data': serializer.data
        })
    
    @action(detail=True, methods=['post'], url_path='items')
    def add_item(self, request, pk=None):
        """Add item to purchase order."""
        purchase_order = self.get_object()
        
        # Check if PO is still open for modifications
        if purchase_order.status == PurchaseOrder.Status.CLOSED:
            return Response({
                'success': False,
                'message': 'Cannot add items to a closed purchase order'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        serializer = OrderItemCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Check for duplicate product
        if purchase_order.order_items.filter(product=serializer.validated_data['product']).exists():
            return Response({
                'success': False,
                'message': 'Product already exists in this purchase order'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        with transaction.atomic():
            # Create order item
            order_item = OrderItem.objects.create(
                po=purchase_order,
                **serializer.validated_data
            )
            
            # Update PO totals
            self._recalculate_po_totals(purchase_order)
        
        response_serializer = OrderItemSerializer(order_item)
        return Response({
            'success': True,
            'message': 'Order item added successfully',
            'data': response_serializer.data
        }, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['put', 'patch'], url_path='items/(?P<item_id>[^/.]+)')
    def update_item(self, request, pk=None, item_id=None):
        """Update order item."""
        purchase_order = self.get_object()
        
        try:
            order_item = purchase_order.order_items.get(order_item_id=item_id)
        except OrderItem.DoesNotExist:
            return Response({
                'success': False,
                'message': 'Order item not found'
            }, status=status.HTTP_404_NOT_FOUND)
        
        if purchase_order.status == PurchaseOrder.Status.CLOSED:
            return Response({
                'success': False,
                'message': 'Cannot modify items of a closed purchase order'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        partial = request.method == 'PATCH'
        serializer = OrderItemCreateSerializer(order_item, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        
        with transaction.atomic():
            serializer.save()
            self._recalculate_po_totals(purchase_order)
        
        response_serializer = OrderItemSerializer(order_item)
        return Response({
            'success': True,
            'message': 'Order item updated successfully',
            'data': response_serializer.data
        })
    
    @action(detail=True, methods=['delete'], url_path='items/(?P<item_id>[^/.]+)')
    def remove_item(self, request, pk=None, item_id=None):
        """Remove order item from purchase order."""
        purchase_order = self.get_object()
        
        try:
            order_item = purchase_order.order_items.get(order_item_id=item_id)
        except OrderItem.DoesNotExist:
            return Response({
                'success': False,
                'message': 'Order item not found'
            }, status=status.HTTP_404_NOT_FOUND)
        
        if purchase_order.status == PurchaseOrder.Status.CLOSED:
            return Response({
                'success': False,
                'message': 'Cannot remove items from a closed purchase order'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if this is the last item
        if purchase_order.order_items.count() <= 1:
            return Response({
                'success': False,
                'message': 'Cannot remove the last item from a purchase order'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        with transaction.atomic():
            product_name = order_item.product.name
            order_item.delete()
            self._recalculate_po_totals(purchase_order)
        
        return Response({
            'success': True,
            'message': f'Order item "{product_name}" removed successfully'
        }, status=status.HTTP_204_NO_CONTENT)
    
    def _recalculate_po_totals(self, purchase_order):
        """Recalculate purchase order totals based on order items."""
        totals = purchase_order.order_items.aggregate(
            total_quantity=Sum('quantity'),
            total_amount=Sum('total_value')
        )
        
        purchase_order.total_quantity = totals['total_quantity'] or Decimal('0.00')
        purchase_order.total_amount = totals['total_amount'] or Decimal('0.00')
        purchase_order.save()
    
    @action(detail=True, methods=['get'], url_path='download-invoice')
    def download_invoice(self, request, pk=None):
        """Download PDF invoice for the purchase order."""
        try:
            purchase_order = self.get_object()
            
            # Check if purchase order has items
            if not purchase_order.order_items.exists():
                return Response({
                    'success': False,
                    'message': 'Cannot generate invoice for purchase order without items'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Generate PDF invoice
            invoice_generator = PurchaseOrderInvoiceGenerator()
            response = invoice_generator.generate_invoice_pdf(purchase_order)
            
            return response
            
        except Exception as e:
            return Response({
                'success': False,
                'message': f'Error generating invoice: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['get'], url_path='download-invoice/(?P<po_no>[^/.]+)')
    def download_invoice_by_po_no(self, request, po_no=None):
        """Download PDF invoice by purchase order number (po_no)."""
        try:
            purchase_order = get_object_or_404(PurchaseOrder, po_no=po_no)

            if not purchase_order.order_items.exists():
                return Response({
                    'success': False,
                    'message': 'Cannot generate invoice for purchase order without items'
                }, status=status.HTTP_400_BAD_REQUEST)

            invoice_generator = PurchaseOrderInvoiceGenerator()
            response = invoice_generator.generate_invoice_pdf(purchase_order)
            return response

        except Exception as e:
            return Response({
                'success': False,
                'message': f'Error generating invoice: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['get'], url_path='supplier-by-po/(?P<po_no>[^/.]+)')
    def get_supplier_by_po(self, request, po_no=None):
        """Get supplier details by purchase order number."""
        try:
            purchase_order = get_object_or_404(PurchaseOrder, po_no=po_no)
            
            supplier = purchase_order.supplier
            return Response({
                'success': True,
                'data': {
                    'supplier_id': supplier.supplier_id,
                    'supplier_name': supplier.name,
                    'license_no': supplier.license_no,
                    'gst_no': supplier.gst_no,
                    'po_no': po_no,
                    'status': purchase_order.status
                }
            })
            
        except PurchaseOrder.DoesNotExist:
            return Response({
                'success': False,
                'message': f'Purchase order with number {po_no} not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'success': False,
                'message': f'Error fetching supplier details: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['patch'], url_path='complete/(?P<po_no>[^/.]+)')
    def complete_po_by_number(self, request, po_no=None):
        """Complete purchase order by PO number - admin or accountant only."""
        # Check if user is admin or accountant
        if request.user.role not in ['ADMIN', 'ACCOUNTANT']:
            return Response(
                {"error": "Only admins and accountants can complete purchase orders"}, 
                status=status.HTTP_403_FORBIDDEN
            )
        
        try:
            purchase_order = get_object_or_404(PurchaseOrder, po_no=po_no)
            
            # Update status to COMPLETE
            purchase_order.status = PurchaseOrder.Status.CLOSED
            purchase_order.save()
            
            return Response({
                'success': True,
                'message': f'Purchase order {purchase_order.po_no} marked as complete',
                'data': {
                    'po_id': purchase_order.po_id,
                    'po_no': purchase_order.po_no,
                    'status': purchase_order.status
                }
            })
            
        except PurchaseOrder.DoesNotExist:
            return Response({
                'success': False,
                'message': f'Purchase order with number {po_no} not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'success': False,
                'message': f'Error completing purchase order: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['get'], url_path='entries/(?P<po_no>[^/.]+)')
    def get_po_entries(self, request, po_no=None):
        """Get all weight bridge entries for a specific PO."""
        try:
            purchase_order = get_object_or_404(PurchaseOrder, po_no=po_no)
            
            # Import here to avoid circular import
            from apps.weight_bridge.models import WeightBridgeEntry
            from apps.weight_bridge.serializers import WeightBridgeEntryWithDeductionSerializer
            
            # Get all entries for this PO with deduction data
            entries = WeightBridgeEntry.objects.filter(po_no=po_no).select_related(
                'supplier'
            ).prefetch_related('deduction').order_by('-entry_time')
            
            # Serialize entries with deduction data
            serializer = WeightBridgeEntryWithDeductionSerializer(entries, many=True)
            
            # Calculate summary stats
            total_entries = entries.count()
            total_quantity = sum(entry.net_weight for entry in entries)
            total_amount = sum(entry.total_amt for entry in entries)
            
            return Response({
                'success': True,
                'data': serializer.data,
                'po_details': {
                    'po_no': purchase_order.po_no,
                    'supplier_name': purchase_order.supplier.name,
                    'po_date': purchase_order.po_date,
                    'rate': purchase_order.total_amount / purchase_order.total_quantity if purchase_order.total_quantity > 0 else 0,
                    'status': purchase_order.status,
                    'po_total_weight_quintals': float(purchase_order.total_quantity),  # PO weight in quintals
                },
                'summary': {
                    'total_entries': total_entries,
                    'total_quantity': float(total_quantity),
                    'total_amount': float(total_amount),
                }
            })
            
        except PurchaseOrder.DoesNotExist:
            return Response({
                'success': False,
                'message': f'Purchase order with number {po_no} not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'success': False,
                'message': f'Error fetching PO entries: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['patch'], url_path='close/(?P<po_no>[^/.]+)')
    def close_po(self, request, po_no=None):
        """Close a PO prematurely - admin or accountant only."""
        # Check if user is admin or accountant
        if request.user.role not in ['ADMIN', 'ACCOUNTANT']:
            return Response(
                {"error": "Only admins and accountants can close purchase orders"}, 
                status=status.HTTP_403_FORBIDDEN
            )
        
        try:
            purchase_order = get_object_or_404(PurchaseOrder, po_no=po_no)
            
            # Check if PO is already closed
            if purchase_order.status == PurchaseOrder.Status.CLOSED:
                return Response({
                    'success': False,
                    'message': f'Purchase order {po_no} is already closed'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Update status to CLOSED
            purchase_order.status = PurchaseOrder.Status.CLOSED
            purchase_order.save()
            
            return Response({
                'success': True,
                'message': f'Purchase order {po_no} has been closed successfully',
                'data': {
                    'po_no': purchase_order.po_no,
                    'status': purchase_order.status,
                    'closed_at': timezone.now().isoformat()
                }
            })
            
        except PurchaseOrder.DoesNotExist:
            return Response({
                'success': False,
                'message': f'Purchase order with number {po_no} not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'success': False,
                'message': f'Error closing purchase order: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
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