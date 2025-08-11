from django.contrib import admin
from .models import (
    WeightBridgeEntry,
    MoistureDeductionConfig,
    BardanaDeductionConfig,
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


@admin.register(MoistureDeductionConfig)
class MoistureDeductionConfigAdmin(admin.ModelAdmin):
    list_display = ['min_moisture', 'max_moisture', 'deduction_percentage', 'description', 'is_active']
    list_filter = ['is_active', 'created_at']
    search_fields = ['description']
    readonly_fields = ['config_id', 'created_at', 'updated_at']
    ordering = ['min_moisture']
    
    fieldsets = (
        ('Configuration', {
            'fields': ('config_id', 'min_moisture', 'max_moisture', 'deduction_percentage', 'description')
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(BardanaDeductionConfig)
class BardanaDeductionConfigAdmin(admin.ModelAdmin):
    list_display = ['bardana_type', 'deduction_per_bag', 'is_active']
    list_filter = ['bardana_type', 'is_active', 'created_at']
    readonly_fields = ['config_id', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Configuration', {
            'fields': ('config_id', 'bardana_type', 'deduction_per_bag')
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
        'weight_entry', 'protein_content', 'moisture_content', 
        'total_deduction_amount', 'final_amount', 'created_at'
    ]
    list_filter = ['created_at', 'weight_entry__supplier']
    search_fields = ['weight_entry__vehicle_no', 'weight_entry__supplier__name']
    readonly_fields = [
        'deduction_id', 'moisture_deduction_percentage', 'moisture_deduction_amount',
        'jute_deduction_amount', 'plastic_deduction_amount', 'total_bags',
        'total_deduction_amount', 'final_amount', 'created_at', 'updated_at'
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
        ('Calculated Deductions', {
            'fields': (
                'moisture_deduction_percentage', 'moisture_deduction_amount',
                'jute_deduction_amount', 'plastic_deduction_amount'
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