from django.contrib import admin
from .models import PurchaseOrder, OrderItem, Deduction


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 1
    readonly_fields = ['order_item_id', 'total_value', 'created_at', 'updated_at']


class DeductionInline(admin.StackedInline):
    model = Deduction
    extra = 0
    readonly_fields = ['deduction_id', 'total_deductions', 'created_at', 'updated_at']


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ['po_no', 'supplier', 'po_date', 'delivery_date', 'status', 'total_amount']
    list_filter = ['status', 'po_date', 'delivery_date', 'created_at']
    search_fields = ['po_no', 'supplier__name']
    readonly_fields = ['po_id', 'created_at', 'updated_at']
    date_hierarchy = 'po_date'
    inlines = [OrderItemInline, DeductionInline]
    
    fieldsets = (
        ('Order Information', {
            'fields': ('po_id', 'po_no', 'supplier', 'created_by')
        }),
        ('Dates', {
            'fields': ('po_date', 'delivery_date')
        }),
        ('Status & Totals', {
            'fields': ('status', 'total_quantity', 'total_amount')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ['po', 'product', 'quantity', 'rate', 'total_value']
    list_filter = ['created_at', 'updated_at']
    search_fields = ['po__po_no', 'product__name']
    readonly_fields = ['order_item_id', 'total_value', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Item Information', {
            'fields': ('order_item_id', 'po', 'product')
        }),
        ('Quantity & Pricing', {
            'fields': ('quantity', 'rate', 'total_value')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Deduction)
class DeductionAdmin(admin.ModelAdmin):
    list_display = ['order', 'protein_deduction', 'moisture_deduction', 'total_deductions']
    list_filter = ['created_at', 'updated_at']
    search_fields = ['order__po_no']
    readonly_fields = ['deduction_id', 'total_deductions', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Order Information', {
            'fields': ('deduction_id', 'order')
        }),
        ('Deduction Details', {
            'fields': ('protein_deduction', 'moisture_deduction', 'hectoliter_deduction', 'bardana_deduction', 'dalali', 'total_deductions')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    ) 