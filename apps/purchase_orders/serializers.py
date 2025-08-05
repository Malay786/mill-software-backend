from rest_framework import serializers
from decimal import Decimal
from django.db import transaction
from django.utils import timezone

from .models import PurchaseOrder, OrderItem, Deduction
from apps.suppliers.models import Supplier
from apps.products.models import Product
from apps.users.models import User


class OrderItemSerializer(serializers.ModelSerializer):
    """
    Serializer for OrderItem model.
    """
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_hsn_code = serializers.CharField(source='product.hsn_code', read_only=True)
    
    class Meta:
        model = OrderItem
        fields = [
            'order_item_id',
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


class OrderItemCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating OrderItems.
    """
    
    class Meta:
        model = OrderItem
        fields = ['product', 'quantity', 'rate']
    
    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError("Quantity must be greater than 0.")
        return value
    
    def validate_rate(self, value):
        if value <= 0:
            raise serializers.ValidationError("Rate must be greater than 0.")
        return value


class DeductionSerializer(serializers.ModelSerializer):
    """
    Serializer for Deduction model.
    """
    
    class Meta:
        model = Deduction
        fields = [
            'deduction_id',
            'protein_deduction',
            'moisture_deduction',
            'hectoliter_deduction',
            'bardana_deduction',
            'dalali',
            'total_deductions',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['deduction_id', 'total_deductions', 'created_at', 'updated_at']


class PurchaseOrderSerializer(serializers.ModelSerializer):
    """
    Serializer for PurchaseOrder model with nested OrderItems.
    """
    supplier_name = serializers.CharField(source='supplier.name', read_only=True)
    supplier_license = serializers.CharField(source='supplier.license_no', read_only=True)
    created_by_name = serializers.CharField(source='created_by.name', read_only=True)
    order_items = OrderItemSerializer(many=True, read_only=True)
    deductions = DeductionSerializer(read_only=True)
    
    class Meta:
        model = PurchaseOrder
        fields = [
            'po_id',
            'po_no',
            'supplier',
            'supplier_name',
            'supplier_license',
            'created_by',
            'created_by_name',
            'po_date',
            'delivery_date',
            'status',
            'total_quantity',
            'total_amount',
            'order_items',
            'deductions',
            'created_at',
            'updated_at'
        ]
        read_only_fields = [
            'po_id', 'total_quantity', 'total_amount', 
            'created_at', 'updated_at'
        ]


class PurchaseOrderCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating PurchaseOrders with nested OrderItems.
    """
    order_items = OrderItemCreateSerializer(many=True)
    
    class Meta:
        model = PurchaseOrder
        fields = [
            'po_no',
            'supplier',
            'po_date',
            'delivery_date',
            'order_items'
        ]
    
    def validate_po_no(self, value):
        """Validate PO number uniqueness."""
        if not value or not value.strip():
            raise serializers.ValidationError("PO number is required.")
        
        po_no_value = value.strip().upper()
        if PurchaseOrder.objects.filter(po_no=po_no_value).exists():
            raise serializers.ValidationError("Purchase order with this PO number already exists.")
        
        return po_no_value
    
    def validate_order_items(self, value):
        """Validate order items data."""
        if not value:
            raise serializers.ValidationError("At least one order item is required.")
        
        # Check for duplicate products
        products = [item['product'] for item in value]
        if len(products) != len(set(products)):
            raise serializers.ValidationError("Duplicate products are not allowed in the same PO.")
        
        return value
    
    def validate(self, attrs):
        """Cross-field validation."""
        po_date = attrs.get('po_date')
        delivery_date = attrs.get('delivery_date')
        
        if delivery_date and po_date and delivery_date < po_date:
            raise serializers.ValidationError({
                'delivery_date': 'Delivery date cannot be before PO date.'
            })
        
        return attrs
    
    @transaction.atomic
    def create(self, validated_data):
        """Create PurchaseOrder with nested OrderItems."""
        order_items_data = validated_data.pop('order_items')
        
        # Set created_by from request context
        validated_data['created_by'] = self.context['request'].user
        
        # Create PurchaseOrder
        purchase_order = PurchaseOrder.objects.create(**validated_data)
        
        # Create OrderItems and calculate totals
        total_quantity = Decimal('0.00')
        total_amount = Decimal('0.00')
        
        for item_data in order_items_data:
            order_item = OrderItem.objects.create(
                po=purchase_order,
                **item_data
            )
            total_quantity += order_item.quantity
            total_amount += order_item.total_value
        
        # Update PO totals
        purchase_order.total_quantity = total_quantity
        purchase_order.total_amount = total_amount
        purchase_order.save()
        
        return purchase_order


class PurchaseOrderUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating PurchaseOrders (without items - items managed separately).
    """
    
    class Meta:
        model = PurchaseOrder
        fields = [
            'po_no',
            'supplier',
            'po_date',
            'delivery_date',
            'status'
        ]
    
    def validate_po_no(self, value):
        """Validate PO number uniqueness during update."""
        if not value or not value.strip():
            raise serializers.ValidationError("PO number cannot be empty.")
        
        po_no_value = value.strip().upper()
        
        # Exclude current instance from uniqueness check
        if self.instance and self.instance.po_no == po_no_value:
            return po_no_value
            
        if PurchaseOrder.objects.filter(po_no=po_no_value).exists():
            raise serializers.ValidationError("Purchase order with this PO number already exists.")
        
        return po_no_value
    
    def validate(self, attrs):
        """Cross-field validation."""
        po_date = attrs.get('po_date', self.instance.po_date if self.instance else None)
        delivery_date = attrs.get('delivery_date', self.instance.delivery_date if self.instance else None)
        
        if delivery_date and po_date and delivery_date < po_date:
            raise serializers.ValidationError({
                'delivery_date': 'Delivery date cannot be before PO date.'
            })
        
        return attrs


class PurchaseOrderStatusSerializer(serializers.ModelSerializer):
    """
    Serializer for updating PO status only.
    """
    
    class Meta:
        model = PurchaseOrder
        fields = ['status']


class PurchaseOrderSummarySerializer(serializers.ModelSerializer):
    """
    Minimal serializer for PO lists and summaries.
    """
    supplier_name = serializers.CharField(source='supplier.name', read_only=True)
    items_count = serializers.SerializerMethodField()
    
    class Meta:
        model = PurchaseOrder
        fields = [
            'po_id',
            'po_no',
            'supplier_name',
            'po_date',
            'delivery_date',
            'status',
            'total_quantity',
            'total_amount',
            'items_count',
            'created_at'
        ]
    
    def get_items_count(self, obj):
        return obj.order_items.count()


class SupplierNotificationSerializer(serializers.Serializer):
    """
    Serializer for sending PO notifications to suppliers.
    """
    email = serializers.EmailField(required=False, help_text="Supplier email address")
    phone = serializers.CharField(required=False, help_text="Supplier phone number")
    message = serializers.CharField(required=False, help_text="Custom message to include")
    
    def validate(self, attrs):
        """Ensure at least one contact method is provided."""
        if not attrs.get('email') and not attrs.get('phone'):
            raise serializers.ValidationError(
                "At least one contact method (email or phone) is required."
            )
        return attrs