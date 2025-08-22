from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    WeightBridgeEntryViewSet,
    DeductionConfigViewSet,
    WeightBridgeDeductionViewSet,
    ProteinDeductionViewSet,
    MoistureDeductionViewSet,
    BardanaDeductionViewSet,
    ExtraDeductionViewSet,
    AdminProteinDeductionViewSet,
    AdminMoistureDeductionViewSet,
    AdminExtraDeductionViewSet
)

app_name = 'weight_bridge'

# Create router and register viewsets
router = DefaultRouter()
router.register(r'entries', WeightBridgeEntryViewSet, basename='weight-bridge-entry')
router.register(r'deduction-configs', DeductionConfigViewSet, basename='deduction-config')
router.register(r'deductions', WeightBridgeDeductionViewSet, basename='deduction')
router.register(r'protein-deductions', ProteinDeductionViewSet, basename='protein-deduction')
router.register(r'moisture-deductions', MoistureDeductionViewSet, basename='moisture-deduction')
router.register(r'bardana-deductions', BardanaDeductionViewSet, basename='bardana-deduction')
router.register(r'extra-deductions', ExtraDeductionViewSet, basename='extra-deduction')
router.register(r'admin/protein-deductions', AdminProteinDeductionViewSet, basename='admin-protein-deduction')
router.register(r'admin/moisture-deductions', AdminMoistureDeductionViewSet, basename='admin-moisture-deduction')
router.register(r'admin/extra-deductions', AdminExtraDeductionViewSet, basename='admin-extra-deduction')

urlpatterns = [
    path('', include(router.urls)),
] 