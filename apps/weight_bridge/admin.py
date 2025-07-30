from django.contrib import admin
from .models import WeightBridgeEntry


@admin.register(WeightBridgeEntry)
class WeightBridgeEntryAdmin(admin.ModelAdmin):
    list_display = ['vehicle_no', 'supplier', 'gross_weight', 'tare_weight', 'net_weight', 'entry_time']
    list_filter = ['entry_time', 'supplier', 'created_at']
    search_fields = ['vehicle_no', 'supplier__name']
    readonly_fields = ['weight_entry_id', 'net_weight', 'created_at', 'updated_at']
    date_hierarchy = 'entry_time'
    
    fieldsets = (
        ('Entry Information', {
            'fields': ('weight_entry_id', 'vehicle_no', 'supplier', 'entry_time')
        }),
        ('Weight Measurements', {
            'fields': ('gross_weight', 'tare_weight', 'net_weight')
        }),
        ('Additional Details', {
            'fields': ('bag_quantity', 'rate', 'total_amt')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    ) 