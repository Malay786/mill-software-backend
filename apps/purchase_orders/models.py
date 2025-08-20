import uuid
from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal

from apps.users.models import User
from apps.suppliers.models import Supplier
from apps.products.models import Product


class PurchaseOrder(models.Model):
    """
    Purchase Order model based on Agra Rollers schema.
    Represents orders placed with suppliers.
    """
    
    class Status(models.TextChoices):
        OPEN = 'OPEN', 'Open'
        PARTIAL = 'PARTIAL', 'Partial'
        CLOSED = 'CLOSED', 'Closed'
    
    class DeliveryType(models.TextChoices):
        FULL = 'FULL', 'Full'
        PARTIAL = 'PARTIAL', 'Partial'

    # Primary key
    po_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    # Purchase order information
    po_no = models.CharField(
        max_length=50,
        unique=True,
        db_index=True,
        help_text="Purchase Order number"
    )
    
    # Foreign keys
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.CASCADE,
        to_field='supplier_id',
        related_name='purchase_orders',
        help_text="Supplier for this purchase order"
    )
    
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        to_field='user_id',
        related_name='created_purchase_orders',
        help_text="User who created this purchase order"
    )
    
    # Dates
    po_date = models.DateField(
        db_index=True,
        help_text="Purchase order date"
    )
    
    delivery_date = models.DateField(
        db_index=True,
        null=True,
        blank=True,
        help_text="Expected delivery date (optional)"
    )
    
    # Status and totals
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.OPEN,
        help_text="Purchase order status"
    )

    # Overall delivery type for this PO, auto-updated based on cumulative delivered weight
    delivery_type = models.CharField(
        max_length=7,
        choices=DeliveryType.choices,
        null=True,
        blank=True,
        db_index=True,
        help_text="Autocalculated: FULL if cumulative delivered >= total quantity, else PARTIAL"
    )
    
    total_quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        default=Decimal('0.00'),
        help_text="Total quantity (weight) in quintals"
    )
    
    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        default=Decimal('0.00'),
        help_text="Total order amount"
    )
    
    # Timestamps
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Order creation timestamp"
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="Last update timestamp"
    )
    
    class Meta:
        db_table = 'purchase_orders'
        verbose_name = 'Purchase Order'
        verbose_name_plural = 'Purchase Orders'
        ordering = ['-po_date']
        indexes = [
            models.Index(fields=['po_no']),
            models.Index(fields=['po_date']),
            models.Index(fields=['delivery_date']),
        ]
    
    def __str__(self):
        return f"PO {self.po_no} - {self.supplier.name}"
    
    @classmethod
    def generate_po_number(cls):
        """
        Generate a unique PO number starting with 'PO' followed by year and sequential number.
        Format: PO-YYYY-XXXX (e.g., PO-2025-0001)
        """
        from django.utils import timezone
        
        current_year = timezone.now().year
        
        # Find the last PO number for current year
        last_po = cls.objects.filter(
            po_no__startswith=f'PO-{current_year}-'
        ).order_by('-po_no').first()
        
        if last_po:
            # Extract the number part and increment
            try:
                last_number = int(last_po.po_no.split('-')[-1])
                next_number = last_number + 1
            except (ValueError, IndexError):
                next_number = 1
        else:
            next_number = 1
        
        # Format with leading zeros (4 digits)
        po_number = f'PO-{current_year}-{next_number:04d}'
        
        return po_number


class OrderItem(models.Model):
    """
    Order Item model based on Agra Rollers schema.
    Represents individual items within a purchase order.
    """
    
    # Primary key
    order_item_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    # Foreign keys
    po = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.CASCADE,
        to_field='po_id',
        related_name='order_items',
        help_text="Purchase order this item belongs to"
    )
    
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        to_field='product_id',
        related_name='order_items',
        help_text="Product being ordered"
    )
    
    # Item details
    quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text="Quantity (weight) in quintals"
    )
    
    rate = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text="Rate per unit"
    )
    
    total_value = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Total value (quantity * rate)"
    )
    
    # Timestamps
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Item creation timestamp"
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="Last update timestamp"
    )
    
    class Meta:
        db_table = 'order_items'
        verbose_name = 'Order Item'
        verbose_name_plural = 'Order Items'
        ordering = ['po', 'product']
        unique_together = [['po', 'product']]  # One product per PO
    
    def save(self, *args, **kwargs):
        """Calculate total_value before saving."""
        self.total_value = self.quantity * self.rate
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.product.name} - {self.po.po_no}"


class Deduction(models.Model):
    """
    Deduction model based on Agra Rollers schema.
    Represents deductions applied to purchase orders.
    """
    
    # Primary key
    deduction_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    # Foreign key (One-to-One relationship with PurchaseOrder)
    order = models.OneToOneField(
        PurchaseOrder,
        on_delete=models.CASCADE,
        to_field='po_id',
        related_name='deductions',
        help_text="Purchase order these deductions apply to"
    )
    
    # Deduction amounts
    protein_deduction = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        default=Decimal('0.00'),
        help_text="Protein-based deduction"
    )
    
    moisture_deduction = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        default=Decimal('0.00'),
        help_text="Moisture-based deduction"
    )
    
    hectoliter_deduction = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        default=Decimal('0.00'),
        help_text="Hectoliter weight deduction"
    )
    
    bardana_deduction = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        default=Decimal('0.00'),
        help_text="Bardana (packaging) deduction"
    )
    
    dalali = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        default=Decimal('0.00'),
        help_text="Dalali (commission) deduction"
    )
    
    total_deductions = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        default=Decimal('0.00'),
        help_text="Total of all deductions"
    )
    
    # Timestamps
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Deduction creation timestamp"
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="Last update timestamp"
    )
    
    class Meta:
        db_table = 'deductions'
        verbose_name = 'Deduction'
        verbose_name_plural = 'Deductions'
        ordering = ['order']
    
    def save(self, *args, **kwargs):
        """Calculate total_deductions before saving."""
        self.total_deductions = (
            self.protein_deduction + 
            self.moisture_deduction + 
            self.hectoliter_deduction + 
            self.bardana_deduction + 
            self.dalali
        )
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"Deductions for PO {self.order.po_no}" 