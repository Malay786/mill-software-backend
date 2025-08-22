from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import PurchaseOrderViewSet

# Create router and register PurchaseOrder viewset
router = DefaultRouter()
router.register(r'', PurchaseOrderViewSet, basename='purchase_orders')

app_name = 'purchase_orders'

urlpatterns = [
    # Purchase Order CRUD endpoints
    path('', include(router.urls)),
]

# Available endpoints:
# GET    /api/v1/purchase-orders/                           - List all POs (with pagination, search, filters)
# POST   /api/v1/purchase-orders/                           - Create new PO with items (PO number auto-generated)
# GET    /api/v1/purchase-orders/{po_id}/                   - Retrieve specific PO with items
# PUT    /api/v1/purchase-orders/{po_id}/                   - Update PO (full)
# PATCH  /api/v1/purchase-orders/{po_id}/                   - Update PO (partial)
# DELETE /api/v1/purchase-orders/{po_id}/                   - Delete PO
# GET    /api/v1/purchase-orders/{po_id}/status/            - Get PO status and quantities
# PATCH  /api/v1/purchase-orders/{po_id}/status/            - Update PO status (admin only)
# PATCH  /api/v1/purchase-orders/{po_id}/complete/          - Complete PO (admin only)
# POST   /api/v1/purchase-orders/{po_id}/send-to-supplier/  - Send PO to supplier
# GET    /api/v1/purchase-orders/{po_id}/download-invoice/  - Download PDF invoice for PO by ID
# GET    /api/v1/purchase-orders/download-invoice/{po_no}/  - Download PDF invoice for PO by number
# GET    /api/v1/purchase-orders/{po_id}/items/             - Get all PO items
# POST   /api/v1/purchase-orders/{po_id}/items/             - Add item to PO
# PUT    /api/v1/purchase-orders/{po_id}/items/{item_id}/   - Update PO item
# DELETE /api/v1/purchase-orders/{po_id}/items/{item_id}/   - Remove item from PO 