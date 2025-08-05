from rest_framework import serializers
from decimal import Decimal

from .models import OrderItem, PurchaseOrder
from apps.products.models import Product


class OrderItemDetailSerializer(serializers.ModelSerializer):
    """
    Detailed serializer for OrderItem with related data.
    """
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_hsn_code = serializers.CharField(source='product.hsn_code', read_only=True)
    po_no = serializers.CharField(source='po.po_no', read_only=True)
    supplier_name = serializers.CharField(source='po.supplier.name', read_only=True)
    po_status = serializers.CharField(source='po.status', read_only=True)
    po_date = serializers.DateField(source='po.po_date', read_only=True)
    
    class Meta:
        model = OrderItem
        fields = [
            'order_item_id',
            'po',
            'po_no',
            'supplier_name',
            'po_status',
            'po_date',
            'product',
            'product_name',
            'product_hsn_code',
            'quantity',
            'rate',
            'total_value',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['order_item_id', 'total_value', 'created_at', 'updated_at']
    
    def validate_quantity(self, value):
        """Validate quantity is positive."""
        if value <= 0:
            raise serializers.ValidationError("Quantity must be greater than 0.")
        return value
    
    def validate_rate(self, value):
        """Validate rate is positive."""
        if value <= 0:
            raise serializers.ValidationError("Rate must be greater than 0.")
        return value
    
    def validate(self, attrs):
        """Cross-field validation."""
        po = attrs.get('po')
        product = attrs.get('product')
        
        # Check if PO is closed
        if po and po.status == PurchaseOrder.Status.CLOSED:
            raise serializers.ValidationError({
                'po': 'Cannot add/modify items for a closed purchase order.'
            })
        
        # Check for duplicate product in same PO (for create)
        if not self.instance and po and product:
            if OrderItem.objects.filter(po=po, product=product).exists():
                raise serializers.ValidationError({
                    'product': 'This product already exists in the selected purchase order.'
                })
        
        # For update, check duplicate only if product or PO changed
        if self.instance and (po != self.instance.po or product != self.instance.product):
            if OrderItem.objects.filter(po=po, product=product).exclude(pk=self.instance.pk).exists():
                raise serializers.ValidationError({
                    'product': 'This product already exists in the selected purchase order.'
                })
        
        return attrs


class OrderItemCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating OrderItems with validation.
    """
    
    class Meta:
        model = OrderItem
        fields = ['po', 'product', 'quantity', 'rate']
    
    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError("Quantity must be greater than 0.")
        return value
    
    def validate_rate(self, value):
        if value <= 0:
            raise serializers.ValidationError("Rate must be greater than 0.")
        return value
    
    def validate(self, attrs):
        """Cross-field validation."""
        po = attrs.get('po')
        product = attrs.get('product')
        
        # Check if PO is closed
        if po.status == PurchaseOrder.Status.CLOSED:
            raise serializers.ValidationError({
                'po': 'Cannot add items to a closed purchase order.'
            })
        
        # Check for duplicate product in same PO
        if OrderItem.objects.filter(po=po, product=product).exists():
            raise serializers.ValidationError({
                'product': 'This product already exists in the selected purchase order.'
            })
        
        return attrs


class OrderItemUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating OrderItems.
    """
    
    class Meta:
        model = OrderItem
        fields = ['quantity', 'rate']  # Only allow updating quantity and rate
    
    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError("Quantity must be greater than 0.")
        return value
    
    def validate_rate(self, value):
        if value <= 0:
            raise serializers.ValidationError("Rate must be greater than 0.")
        return value
    
    def validate(self, attrs):
        """Check if PO is still open for modifications."""
        if self.instance.po.status == PurchaseOrder.Status.CLOSED:
            raise serializers.ValidationError(
                'Cannot modify items of a closed purchase order.'
            )
        return attrs


class OrderItemSummarySerializer(serializers.ModelSerializer):
    """
    Summary serializer for OrderItem lists.
    """
    product_name = serializers.CharField(source='product.name', read_only=True)
    po_no = serializers.CharField(source='po.po_no', read_only=True)
    supplier_name = serializers.CharField(source='po.supplier.name', read_only=True)
    
    class Meta:
        model = OrderItem
        fields = [
            'order_item_id',
            'po_no',
            'supplier_name',
            'product_name',
            'quantity',
            'rate',
            'total_value',
            'created_at'
        ]


class BulkOrderItemUpdateSerializer(serializers.Serializer):
    """
    Serializer for bulk updating multiple order items.
    """
    items = serializers.ListField(
        child=serializers.DictField(),
        min_length=1,
        help_text="List of items to update with their new values"
    )
    
    def validate_items(self, value):
        """Validate bulk update items."""
        for item in value:
            # Validate required fields
            if 'order_item_id' not in item:
                raise serializers.ValidationError("Each item must have 'order_item_id'.")
            
            # Validate at least one field to update
            allowed_fields = ['quantity', 'rate']
            if not any(field in item for field in allowed_fields):
                raise serializers.ValidationError(
                    f"Each item must have at least one field to update: {allowed_fields}"
                )
            
            # Validate quantity and rate if provided
            if 'quantity' in item and item['quantity'] <= 0:
                raise serializers.ValidationError("Quantity must be greater than 0.")
            if 'rate' in item and item['rate'] <= 0:
                raise serializers.ValidationError("Rate must be greater than 0.")
        
        return value


class OrderItemAnalyticsSerializer(serializers.Serializer):
    """
    Serializer for order items analytics data.
    """
    total_items = serializers.IntegerField()
    total_quantity = serializers.DecimalField(max_digits=15, decimal_places=2)
    total_value = serializers.DecimalField(max_digits=15, decimal_places=2)
    avg_rate = serializers.DecimalField(max_digits=10, decimal_places=2)
    unique_products = serializers.IntegerField()
    unique_suppliers = serializers.IntegerField()
    by_status = serializers.DictField()
    by_product = serializers.ListField()
    by_supplier = serializers.ListField()