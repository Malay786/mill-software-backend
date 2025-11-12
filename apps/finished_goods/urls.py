from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import FinishedGoodsEntryViewSet

# Create router and register viewsets
router = DefaultRouter()
router.register(r'entries', FinishedGoodsEntryViewSet, basename='finished-goods-entry')

app_name = 'finished_goods'

urlpatterns = [
    # Finished Goods Entry CRUD endpoints
    path('', include(router.urls)),
]

# Available endpoints:
# GET    /api/v1/finished-goods/entries/                     - List all entries (with pagination, search, filters)
# POST   /api/v1/finished-goods/entries/                     - Create new entry (empty truck arrival)
# GET    /api/v1/finished-goods/entries/{entry_id}/          - Retrieve specific entry
# PUT    /api/v1/finished-goods/entries/{entry_id}/         - Update entry (full)
# PATCH  /api/v1/finished-goods/entries/{entry_id}/         - Update entry (partial)
# DELETE /api/v1/finished-goods/entries/{entry_id}/         - Delete entry
# POST   /api/v1/finished-goods/entries/{entry_id}/mark-loaded/ - Mark entry as loaded (simple workflow)
# POST   /api/v1/finished-goods/entries/complete-truck-out/   - Complete truck out with all details and bill image
# GET    /api/v1/finished-goods/entries/pending/             - Get all pending entries (not loaded)
# GET    /api/v1/finished-goods/entries/loaded/              - Get all loaded entries (departed)
# POST   /api/v1/finished-goods/entries/{entry_id}/upload-bill-image/ - Upload bill image
# GET    /api/v1/finished-goods/entries/{entry_id}/bill-image/ - Get bill image download URL
# GET    /api/v1/finished-goods/entries/{entry_id}/download-pdf/ - Download PDF with bill and bilti images

