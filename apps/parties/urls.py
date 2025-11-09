from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import PartyViewSet

# Create router and register Party viewset
router = DefaultRouter()
router.register(r'', PartyViewSet, basename='parties')

app_name = 'parties'

urlpatterns = [
    # Party CRUD endpoints
    path('', include(router.urls)),
]

# Available endpoints:
# GET    /api/v1/parties/                     - List all parties (with pagination, search, filters)
# POST   /api/v1/parties/                     - Create new party
# GET    /api/v1/parties/{party_id}/          - Retrieve specific party
# PUT    /api/v1/parties/{party_id}/          - Update party (full)
# PATCH  /api/v1/parties/{party_id}/          - Update party (partial)
# DELETE /api/v1/parties/{party_id}/          - Delete party
# GET    /api/v1/parties/dropdown/            - Get parties for dropdown
# GET    /api/v1/parties/search/              - Search parties (?q=search_term)




