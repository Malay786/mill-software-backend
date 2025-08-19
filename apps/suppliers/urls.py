from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import SupplierViewSet

# Create router and register Supplier viewset
router = DefaultRouter()
router.register(r'', SupplierViewSet, basename='suppliers')

app_name = 'suppliers'

urlpatterns = [
    # Supplier CRUD endpoints
    path('', include(router.urls)),
]

# Available endpoints:
# GET    /api/v1/suppliers/                     - List all suppliers (with pagination, search, filters)
# POST   /api/v1/suppliers/                     - Create new supplier
# GET    /api/v1/suppliers/{supplier_id}/       - Retrieve specific supplier
# PUT    /api/v1/suppliers/{supplier_id}/       - Update supplier (full)
# PATCH  /api/v1/suppliers/{supplier_id}/       - Update supplier (partial)
# DELETE /api/v1/suppliers/{supplier_id}/       - Delete supplier
# GET    /api/v1/suppliers/dropdown/            - Get suppliers for dropdown
# GET    /api/v1/suppliers/search/              - Search suppliers (?q=search_term)
# GET    /api/v1/suppliers/gst-name/            - Get supplier name by GST number (?gst_no=GST_NUMBER)
# GET    /api/v1/suppliers/{supplier_id}/purchase-orders/ - Get supplier's purchase orders (future) 