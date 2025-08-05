from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ProductViewSet

# Create router and register Product viewset
router = DefaultRouter()
router.register(r'', ProductViewSet, basename='products')

app_name = 'products'

urlpatterns = [
    # Product CRUD endpoints
    path('', include(router.urls)),
]

# Available endpoints:
# GET    /api/v1/products/                     - List all products (with pagination, search, filters)
# POST   /api/v1/products/                     - Create new product
# GET    /api/v1/products/{product_id}/        - Retrieve specific product
# PUT    /api/v1/products/{product_id}/        - Update product (full)
# PATCH  /api/v1/products/{product_id}/        - Update product (partial)
# DELETE /api/v1/products/{product_id}/        - Delete product
# GET    /api/v1/products/dropdown/            - Get products for dropdown
# GET    /api/v1/products/hsn-codes/           - Get unique HSN codes
# GET    /api/v1/products/search/              - Search products (?q=search_term)
# GET    /api/v1/products/{product_id}/orders/ - Get product's orders (future) 