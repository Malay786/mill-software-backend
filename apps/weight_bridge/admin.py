from django.contrib import admin
from .models import (
    WeightBridgeEntry,
    DeductionConfig,
    WeightBridgeDeduction
)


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


@admin.register(DeductionConfig)
class DeductionConfigAdmin(admin.ModelAdmin):
    list_display = ['bardana_type', 'broker', 'op_inop', 'up_oup', 'dalali_factor', 'is_active']
    list_filter = ['bardana_type', 'broker', 'op_inop', 'up_oup', 'is_active', 'created_at']
    search_fields = ['broker', 'bardana_type']
    readonly_fields = ['config_id', 'created_at', 'updated_at']
    ordering = ['bardana_type', 'broker']
    
    fieldsets = (
        ('Configuration', {
            'fields': ('config_id', 'bardana_type', 'dalali_factor')
        }),
        ('Broker Details', {
            'fields': ('broker', 'op_inop', 'up_oup')
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(WeightBridgeDeduction)
class WeightBridgeDeductionAdmin(admin.ModelAdmin):
    list_display = [
        'weight_entry', 'broker', 'op_inop', 'up_oup', 'protein_content', 'moisture_content', 
        'total_deduction_amount', 'final_amount', 'created_at'
    ]
    list_filter = ['created_at', 'weight_entry__supplier', 'broker', 'op_inop', 'up_oup']
    search_fields = ['weight_entry__vehicle_no', 'weight_entry__supplier__name']
    readonly_fields = [
        'deduction_id', 'moisture_deduction_percentage', 'moisture_deduction_amount',
        'total_bags', 'bardana_deduction_amount', 'dalali_amount', 'labour_amount',
        'tds_amount', 'cd1_percentage_amount', 'total_deduction_amount', 'final_amount',
        'created_at', 'updated_at'
    ]
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('deduction_id', 'weight_entry')
        }),
        ('Quality Parameters', {
            'fields': ('protein_content', 'moisture_content', 'hecto_litre_weight')
        }),
        ('Bardana Details', {
            'fields': ('jute_bags_count', 'plastic_bags_count')
        }),
        ('Broker and Status', {
            'fields': ('broker', 'op_inop', 'up_oup')
        }),
        ('Calculated Deductions', {
            'fields': (
                'moisture_deduction_percentage', 'moisture_deduction_amount',
                'bardana_deduction_amount', 'dalali_amount', 'labour_amount',
                'tds_amount', 'cd1_percentage_amount'
            ),
            'classes': ('collapse',)
        }),
        ('Summary', {
            'fields': ('total_bags', 'total_deduction_amount', 'final_amount')
        }),
        ('Remarks', {
            'fields': ('moisture_remark', 'bardana_remark')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def save_model(self, request, obj, form, change):
        """Recalculate deductions when saving."""
        obj.calculate_deductions()
        super().save_model(request, obj, form, change) 