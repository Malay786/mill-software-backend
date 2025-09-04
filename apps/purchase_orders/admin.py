from django.contrib import admin
from .models import PurchaseOrder, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 1
    readonly_fields = ['order_item_id', 'total_value', 'created_at', 'updated_at']





@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ['po_no', 'supplier', 'po_date', 'delivery_date', 'status', 'total_amount', 'left_quantity']
    list_filter = ['status', 'po_date', 'delivery_date', 'created_at']
    search_fields = ['po_no', 'supplier__name']
    readonly_fields = ['po_id', 'left_quantity', 'created_at', 'updated_at']
    date_hierarchy = 'po_date'
    inlines = [OrderItemInline]
    
    fieldsets = (
        ('Order Information', {
            'fields': ('po_id', 'po_no', 'supplier', 'created_by')
        }),
        ('Dates', {
            'fields': ('po_date', 'delivery_date')
        }),
        ('Status & Totals', {
            'fields': ('status', 'total_quantity', 'total_amount', 'left_quantity')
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


 