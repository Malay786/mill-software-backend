from django.contrib import admin
from .models import Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'hsn_code', 'created_at']
    list_filter = ['created_at', 'updated_at']
    search_fields = ['name', 'hsn_code']
    readonly_fields = ['product_id', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Product Information', {
            'fields': ('product_id', 'name', 'hsn_code')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    ) 