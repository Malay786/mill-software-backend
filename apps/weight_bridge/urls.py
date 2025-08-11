from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    WeightBridgeEntryViewSet,
    MoistureDeductionConfigViewSet,
    BardanaDeductionConfigViewSet,
    WeightBridgeDeductionViewSet
)

app_name = 'weight_bridge'

# Create router and register viewsets
router = DefaultRouter()
router.register(r'entries', WeightBridgeEntryViewSet, basename='weight-bridge-entry')
router.register(r'moisture-configs', MoistureDeductionConfigViewSet, basename='moisture-config')
router.register(r'bardana-configs', BardanaDeductionConfigViewSet, basename='bardana-config')
router.register(r'deductions', WeightBridgeDeductionViewSet, basename='deduction')

urlpatterns = [
    path('api/', include(router.urls)),
] 