from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .item_views import OrderItemViewSet

# Create router and register OrderItem viewset
router = DefaultRouter()
router.register(r'', OrderItemViewSet, basename='order_items')

app_name = 'order_items'

urlpatterns = [
    # Order Item CRUD endpoints
    path('', include(router.urls)),
]

# Available endpoints:
# GET    /api/v1/order-items/                           - List all order items (with pagination, search, filters)
# POST   /api/v1/order-items/                           - Create new order item
# GET    /api/v1/order-items/{item_id}/                 - Retrieve specific order item
# PUT    /api/v1/order-items/{item_id}/                 - Update order item (full)
# PATCH  /api/v1/order-items/{item_id}/                 - Update order item (partial)
# DELETE /api/v1/order-items/{item_id}/                 - Delete order item
# POST   /api/v1/order-items/bulk-update/               - Bulk update multiple items
# GET    /api/v1/order-items/analytics/                 - Get analytics data
# GET    /api/v1/order-items/by-product/{product_id}/   - Get items by product
# GET    /api/v1/order-items/by-supplier/{supplier_id}/ - Get items by supplier
# GET    /api/v1/order-items/pending/                   - Get pending order items