from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    WeightBridgeEntryViewSet,
    DeductionConfigViewSet,
    WeightBridgeDeductionViewSet
)

app_name = 'weight_bridge'

# Create router and register viewsets
router = DefaultRouter()
router.register(r'entries', WeightBridgeEntryViewSet, basename='weight-bridge-entry')
router.register(r'deduction-configs', DeductionConfigViewSet, basename='deduction-config')
router.register(r'deductions', WeightBridgeDeductionViewSet, basename='deduction')

urlpatterns = [
    path('api/', include(router.urls)),
] 