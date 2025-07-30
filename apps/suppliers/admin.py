from django.contrib import admin
from .models import Supplier


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ['name', 'license_no', 'gst_no', 'phone', 'created_at']
    list_filter = ['created_at', 'updated_at']
    search_fields = ['name', 'license_no', 'gst_no', 'phone']
    readonly_fields = ['supplier_id', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('supplier_id', 'name', 'license_no')
        }),
        ('Contact Information', {
            'fields': ('phone', 'address')
        }),
        ('Business Information', {
            'fields': ('gst_no', 'mandi_samiti_name')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    ) 