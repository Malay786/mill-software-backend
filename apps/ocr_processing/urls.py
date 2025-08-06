from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import OCRProcessingViewSet

router = DefaultRouter()
router.register(r'ocr', OCRProcessingViewSet, basename='ocr')

urlpatterns = [
    path('', include(router.urls)),
]