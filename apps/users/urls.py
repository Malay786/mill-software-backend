from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (
    TokenRefreshView,
)
from .views import UserViewSet, BrokerViewSet, CustomTokenObtainPairView

# Create router and register viewsets
router = DefaultRouter()
router.register(r'brokers', BrokerViewSet, basename='brokers')
router.register(r'', UserViewSet, basename='users')

app_name = 'users'

urlpatterns = [
    # JWT Authentication endpoints
    path('auth/login/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    
    # User CRUD endpoints
    path('', include(router.urls)),
]

# Available endpoints:
# POST   /api/v1/users/auth/login/              - Login (get JWT tokens)
# POST   /api/v1/users/auth/refresh/            - Refresh JWT token
# GET    /api/v1/users/                         - List all users
# POST   /api/v1/users/                         - Create new user
# GET    /api/v1/users/{user_id}/               - Retrieve specific user
# PUT    /api/v1/users/{user_id}/               - Update user (full)
# PATCH  /api/v1/users/{user_id}/               - Update user (partial)
# DELETE /api/v1/users/{user_id}/               - Delete user (soft delete)
# POST   /api/v1/users/{user_id}/change-password/ - Change user password
# POST   /api/v1/users/{user_id}/activate/      - Activate user
# POST   /api/v1/users/{user_id}/deactivate/    - Deactivate user

# Broker endpoints:
# GET    /api/v1/users/brokers/                 - List all brokers
# POST   /api/v1/users/brokers/                 - Create new broker
# GET    /api/v1/users/brokers/{broker_id}/     - Retrieve specific broker
# PUT    /api/v1/users/brokers/{broker_id}/     - Update broker (full)
# PATCH  /api/v1/users/brokers/{broker_id}/     - Update broker (partial)
# DELETE /api/v1/users/brokers/{broker_id}/     - Delete broker
# GET    /api/v1/users/brokers/my-profile/      - Get current broker's profile 