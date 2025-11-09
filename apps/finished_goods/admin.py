from django.contrib import admin
from .models import FinishedGoodsEntry


@admin.register(FinishedGoodsEntry)
class FinishedGoodsEntryAdmin(admin.ModelAdmin):
    list_display = [
        'vehicle_no',
        'empty_truck_weight',
        'entry_time',
        'is_loaded',
        'loaded_weight',
        'departure_time',
        'created_at'
    ]
    list_filter = ['is_loaded', 'entry_time', 'departure_time']
    search_fields = ['vehicle_no']
    readonly_fields = ['entry_id', 'created_at', 'updated_at']
    date_hierarchy = 'entry_time'
    
    fieldsets = (
        ('Entry Information', {
            'fields': ('entry_id', 'vehicle_no', 'empty_truck_weight', 'entry_time')
        }),
        ('Loading Status', {
            'fields': ('is_loaded', 'loaded_weight', 'departure_time')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_readonly_fields(self, request, obj=None):
        """Make certain fields readonly based on state."""
        readonly = list(self.readonly_fields)
        if obj and obj.is_loaded:
            # If entry is loaded, make loading-related fields readonly
            readonly.extend(['is_loaded', 'loaded_weight', 'departure_time'])
        return readonly


