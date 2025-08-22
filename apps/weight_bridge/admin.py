from django.contrib import admin
from .models import (
    WeightBridgeEntry,
    DeductionConfig,
    WeightBridgeDeduction,
    ProteinDeduction,
    MoistureDeduction,
    ExtraDeduction
)


@admin.register(WeightBridgeEntry)
class WeightBridgeEntryAdmin(admin.ModelAdmin):
    list_display = ['vehicle_no', 'supplier', 'gross_weight', 'tare_weight', 'net_weight', 'bill_weight', 'qa_status', 'entry_time']
    list_filter = ['entry_time', 'supplier', 'created_at']
    search_fields = ['vehicle_no', 'supplier__name', 'po_no', 'bill_no']
    readonly_fields = ['weight_entry_id', 'net_weight', 'created_at', 'updated_at']
    date_hierarchy = 'entry_time'
    
    fieldsets = (
        ('Entry Information', {
            'fields': ('weight_entry_id', 'vehicle_no', 'supplier', 'entry_time')
        }),
        ('Weight Measurements', {
            'fields': ('gross_weight', 'tare_weight', 'net_weight', 'bill_weight')
        }),
        ('Additional Details', {
            'fields': ('bag_quantity', 'rate', 'total_amt')
        }),
        ('Purchase Order & Billing', {
            'fields': ('po_no', 'bill_no')
        }),
        ('Status', {
            'fields': ('truckout', 'qa_status')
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
        'deduction_id', 'weight_entry', 'op_inop', 'total_deduction_amount',
        'quality_deduction', 'bardana_deduction', 'bal_sauda', 'bill_extra',
        'dalali_amount', 'labour_amount', 'created_at'
    ]
    list_filter = ['created_at', 'weight_entry__supplier', 'op_inop']
    search_fields = ['weight_entry__vehicle_no', 'weight_entry__supplier__name']
    
    readonly_fields = [
        'deduction_id', 'weight_entry', 'total_deduction_amount', 'bill_extra', 'created_at', 'updated_at'
    ]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('deduction_id', 'weight_entry', 'op_inop')
        }),
        ('Deduction Amounts', {
            'fields': ('quality_deduction', 'bardana_deduction', 'bal_sauda', 'bill_extra')
        }),
        ('Calculated Fields', {
            'fields': ('total_deduction_amount', 'dalali_amount', 'labour_amount', 'hecto_litre_weight')
        }),
        ('Other Deductions', {
            'fields': ('variation', 'variation_deduction_amount', 'tds_amount', 'cd1_percentage_amount')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def save_model(self, request, obj, form, change):
        """Recalculate deductions when saving."""
        obj.calculate_total_deduction()
        super().save_model(request, obj, form, change)


@admin.register(ProteinDeduction)
class ProteinDeductionAdmin(admin.ModelAdmin):
    list_display = ['deduction', 'stack_no', 'protein_percentage', 'deduction_percentage', 'no_of_bags', 'deduction_amount', 'created_at']
    list_filter = ['created_at', 'deduction__weight_entry__supplier', 'stack_no']
    search_fields = ['deduction__weight_entry__vehicle_no', 'remark']
    readonly_fields = ['id', 'created_at', 'updated_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'deduction', 'stack_no')
        }),
        ('Protein Details', {
            'fields': ('protein_percentage', 'deduction_percentage')
        }),
        ('Bag Information', {
            'fields': ('no_of_bags',)
        }),
        ('Deduction Amount', {
            'fields': ('deduction_amount',)
        }),
        ('Additional Information', {
            'fields': ('remark',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(MoistureDeduction)
class MoistureDeductionAdmin(admin.ModelAdmin):
    list_display = ['deduction', 'stack_no', 'moisture_percentage', 'deduction_percentage', 'no_of_bags', 'deduction_amount', 'created_at']
    list_filter = ['created_at', 'deduction__weight_entry__supplier', 'stack_no']
    search_fields = ['deduction__weight_entry__vehicle_no', 'remark']
    readonly_fields = ['id', 'created_at', 'updated_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'deduction', 'stack_no')
        }),
        ('Moisture Details', {
            'fields': ('moisture_percentage', 'deduction_percentage')
        }),
        ('Bag Information', {
            'fields': ('no_of_bags',)
        }),
        ('Deduction Amount', {
            'fields': ('deduction_amount',)
        }),
        ('Additional Information', {
            'fields': ('remark',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(ExtraDeduction)
class ExtraDeductionAdmin(admin.ModelAdmin):
    list_display = ['deduction', 'remark', 'deduction_percentage', 'no_of_bags', 'deduction_amount', 'created_at']
    list_filter = ['created_at', 'deduction__weight_entry__supplier']
    search_fields = ['deduction__weight_entry__vehicle_no', 'remark']
    readonly_fields = ['id', 'created_at', 'updated_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'deduction')
        }),
        ('Extra Deduction Details', {
            'fields': ('remark', 'deduction_percentage')
        }),
        ('Bag Information', {
            'fields': ('no_of_bags',)
        }),
        ('Deduction Amount', {
            'fields': ('deduction_amount',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    ) 