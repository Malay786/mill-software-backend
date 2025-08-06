"""
URL configuration for agraroller_backend project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/users/', include('apps.users.urls')),
    path('api/v1/suppliers/', include('apps.suppliers.urls')),
    path('api/v1/products/', include('apps.products.urls')),
    path('api/v1/purchase-orders/', include('apps.purchase_orders.urls')),
    path('api/v1/order-items/', include('apps.purchase_orders.item_urls')),
    path('api/v1/weight-bridge/', include('apps.weight_bridge.urls')),
    path('api/v1/', include('apps.ocr_processing.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT) 