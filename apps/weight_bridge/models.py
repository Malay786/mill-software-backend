import uuid
from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal
import math

from apps.suppliers.models import Supplier


class WeightBridgeEntry(models.Model):
    """
    Weight Bridge Entry model based on Agra Rollers schema.
    Represents vehicle weight measurements at the weight bridge.
    """
    
    # Primary key
    weight_entry_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    # Vehicle information
    vehicle_no = models.CharField(
        max_length=20,
        db_index=True,
        help_text="Vehicle registration number"
    )
    
    # Weight measurements
    gross_weight = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Gross weight of vehicle with load"
    )
    
    tare_weight = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        default=Decimal('0.00'),
        help_text="Tare weight of empty vehicle (set when truck leaves)"
    )
    
    net_weight = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Net weight of cargo (gross - tare)"
    )
    
    # Bill weight (can be adjusted independently of computed net weight if needed)
    bill_weight = models.DecimalField(
         max_digits=10,
         decimal_places=2,
         validators=[MinValueValidator(Decimal('0.00'))],
         default=Decimal('0.00'),
         help_text="Bill weight used for invoicing (may differ from net_weight)"
     )
    
    # Foreign key
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.CASCADE,
        to_field='supplier_id',
        related_name='weight_entries',
        help_text="Supplier for this delivery"
    )
    
    # Entry timestamp
    entry_time = models.DateTimeField(
        db_index=True,
        help_text="Time when weight entry was recorded"
    )
    
    # Additional fields from schema
    total_amt = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        default=Decimal('0.00'),
        help_text="Total amount for this delivery"
    )
    
    bag_quantity = models.IntegerField(
        validators=[MinValueValidator(0)],
        default=0,
        help_text="Number of bags"
    )
    
    rate = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        default=Decimal('0.00'),
        help_text="Rate per unit"
    )

    # Optional linkage to a Purchase Order by number
    po_no = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        db_index=True,
        help_text="Purchase Order number associated with this entry (optional)"
    )

    # Billing details
    bill_no = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        db_index=True,
        help_text="Bill/Invoice number for this entry (optional)"
    )

    bill_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        default=Decimal('0.00'),
        help_text="Bill/Invoice amount for this entry (optional)"
    )
    
    # Truck status
    truckout = models.BooleanField(
        default=False,
        help_text="Whether the truck has left the premises"
    )
    
    # Timestamps
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Entry creation timestamp"
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="Last update timestamp"
    )
    
    class Meta:
        db_table = 'weight_bridge_entries'
        verbose_name = 'Weight Bridge Entry'
        verbose_name_plural = 'Weight Bridge Entries'
        ordering = ['-entry_time']
        indexes = [
            models.Index(fields=['vehicle_no']),
            models.Index(fields=['entry_time']),
        ]
    
    def save(self, *args, **kwargs):
        """Calculate net_weight before saving."""
        # Only calculate net_weight if tare_weight is set (not 0)
        if self.tare_weight > 0:
            self.net_weight = self.gross_weight - self.tare_weight
        else:
            # If tare_weight is 0, net_weight should also be 0 initially
            self.net_weight = Decimal('0.00')
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"Vehicle {self.vehicle_no} - {self.supplier.name} ({self.entry_time.strftime('%Y-%m-%d %H:%M')})"


class PartialOrder(models.Model):
    """
    Records partial deliveries against a purchase order number.
    Created when a weight bridge entry is marked as PARTIAL.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    po_no = models.CharField(
        max_length=50,
        db_index=True,
        help_text="Purchase Order number"
    )

    weight_entry = models.OneToOneField(
        WeightBridgeEntry,
        on_delete=models.CASCADE,
        related_name='partial_order_record',
        help_text="Associated weight bridge entry"
    )

    order_weight = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Bill weight of this partial delivery"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'partial_orders'
        verbose_name = 'Partial Order'
        verbose_name_plural = 'Partial Orders'
        indexes = [
            models.Index(fields=['po_no']),
        ]

    def __str__(self):
        return f"Partial PO {self.po_no} - {self.order_weight}"

class DeductionConfig(models.Model):
    """
    Configuration for deductions including bardana, dalali, labour, TDS, and CD1%.
    """
    
    BARDANA_TYPES = [
        ('jute', 'Jute'),
        ('plastic', 'Plastic'),
    ]
    
    BROKER_CHOICES = [
        ('k', 'K'),
        ('s', 'S'),
        ('p', 'P'),
        ('u', 'U'),
        ('r', 'R'),
        ('a', 'A'),
        ('v', 'V'),
    ]
    
    OP_INOP_CHOICES = [
        ('op', 'OP'),
        ('inop', 'INOP'),
    ]
    
    UP_OUP_CHOICES = [
        ('up', 'UP'),
        ('oup', 'OUP'),
    ]
    
    config_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    bardana_type = models.CharField(
        max_length=10,
        choices=BARDANA_TYPES,
        help_text="Type of bardana"
    )
    
    dalali_factor = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('6.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Dalali factor (default: 6)"
    )
    
    broker = models.CharField(
        max_length=1,
        choices=BROKER_CHOICES,
        help_text="Broker type"
    )
    
    op_inop = models.CharField(
        max_length=4,
        choices=OP_INOP_CHOICES,
        help_text="OP/INOP status"
    )
    
    up_oup = models.CharField(
        max_length=4,
        choices=UP_OUP_CHOICES,
        help_text="UP/OUP status"
    )
    
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this configuration is active"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'deduction_configs'
        verbose_name = 'Deduction Configuration'
        verbose_name_plural = 'Deduction Configurations'
        unique_together = ['bardana_type', 'broker', 'op_inop', 'up_oup']
    
    def __str__(self):
        return f"{self.get_bardana_type_display()} - {self.broker} - {self.op_inop} - {self.up_oup}"


class WeightBridgeDeduction(models.Model):
    """
    Main deduction table that serves as the central reference for all deduction types.
    Contains the total deduction amount and links to specific deduction type tables.
    """
    
    OP_INOP_CHOICES = [
        ('op', 'OP'),
        ('inop', 'INOP'),
    ]
    
    deduction_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    weight_entry = models.OneToOneField(
        WeightBridgeEntry,
        on_delete=models.CASCADE,
        related_name='deduction',
        help_text="Associated weight bridge entry"
    )
    
    # Status fields
    op_inop = models.CharField(
        max_length=4,
        choices=OP_INOP_CHOICES,
        help_text="OP/INOP status"
    )
    
    # Total calculations
    total_deduction_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Total deduction amount from all deduction types"
    )
    
    final_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Final amount after all deductions"
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'weight_bridge_deductions'
        verbose_name = 'Weight Bridge Deduction'
        verbose_name_plural = 'Weight Bridge Deductions'
    
    def __str__(self):
        return f"Deduction for {self.weight_entry.vehicle_no} - ₹{self.total_deduction_amount}"
    
    def calculate_total_deduction(self):
        """Calculate total deduction amount from all related deduction types."""
        total = Decimal('0.00')
        
        # Get dalali_factor from DeductionConfig based on op_inop status
        try:
            # For now, use a default factor of 6.00, but this should be enhanced
            # to get the actual factor from DeductionConfig based on op_inop and other criteria
            dalali_factor = Decimal('6.00')
            
            # TODO: Enhance this to get factor from DeductionConfig
            # config = DeductionConfig.objects.filter(
            #     op_inop=self.op_inop,
            #     is_active=True
            # ).first()
            # dalali_factor = config.dalali_factor if config else Decimal('6.00')
            
        except Exception:
            dalali_factor = Decimal('6.00')
        
        # Auto-calculate dalali_amount and labour_amount based on dalali_factor and bill_weight
        bill_weight = self.weight_entry.bill_weight or Decimal('0.00')
        self.dalali_amount = dalali_factor * bill_weight
        self.labour_amount = dalali_factor * bill_weight
        
        # Add dalali and labour amounts to total
        total += self.dalali_amount
        total += self.labour_amount
        
        # Calculate protein deductions (percentage-based)
        for protein_deduction in self.protein_deductions.all():
            # Calculate amount from percentage: (deduction_percentage / 100) * bill_weight
            protein_amount = (protein_deduction.deduction_percentage / Decimal('100.00')) * bill_weight
            total += protein_amount
        
        # Calculate moisture deductions (percentage-based)
        for moisture_deduction in self.moisture_deductions.all():
            # Calculate amount from percentage: (deduction_percentage / 100) * bill_weight
            moisture_amount = (moisture_deduction.deduction_percentage / Decimal('100.00')) * bill_weight
            total += moisture_amount
        
        # Sum bardana deductions (amount-based)
        for bardana_deduction in self.bardana_deductions.all():
            total += bardana_deduction.deduction_amount
        
        # Calculate extra deductions (percentage-based)
        for extra_deduction in self.extra_deductions.all():
            # Calculate amount from percentage: (deduction_percentage / 100) * bill_weight
            extra_amount = (extra_deduction.deduction_percentage / Decimal('100.00')) * bill_weight
            total += extra_amount
        
        # Add other fixed amounts
        total += self.variation_deduction_amount
        total += self.tds_amount
        total += self.cd1_percentage_amount
        
        self.total_deduction_amount = total
        self.final_amount = self.weight_entry.total_amt - total
        return total

    # Measurement field
    hecto_litre_weight = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Hectolitre weight (optional)"
    )

    # Commercial deductions and charges
    dalali_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Dalali/commission amount (auto-calculated from config)"
    )
    
    variation = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Variation value (weight/amount variation)"
    )
    
    variation_deduction_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Deduction amount due to variation"
    )
    
    labour_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Labour/handling charge (auto-calculated: dalali_factor * bill_weight)"
    )
    
    tds_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="TDS amount"
    )
    
    cd1_percentage_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="CD1% amount"
    )


class ProteinDeduction(models.Model):
    """
    Protein deduction details with support for multiple stacks.
    """
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    deduction = models.ForeignKey(
        WeightBridgeDeduction,
        on_delete=models.CASCADE,
        related_name='protein_deductions',
        help_text="Associated main deduction"
    )
    
    stack_no = models.IntegerField(
        validators=[MinValueValidator(1)],
        help_text="Stack number (1, 2, 3, etc.)"
    )
    
    protein_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Protein percentage for this stack"
    )
    
    remark = models.TextField(
        blank=True,
        help_text="Remarks for this protein deduction"
    )
    
    deduction_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Deduction percentage for this protein stack"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'protein_deductions'
        verbose_name = 'Protein Deduction'
        verbose_name_plural = 'Protein Deductions'
        # Removed unique constraint to allow multiple entries with same stack_no
    
    def __str__(self):
        return f"Protein Stack {self.stack_no} - {self.protein_percentage}% - {self.deduction_percentage}%"


class MoistureDeduction(models.Model):
    """
    Moisture deduction details with support for multiple stacks.
    """
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    deduction = models.ForeignKey(
        WeightBridgeDeduction,
        on_delete=models.CASCADE,
        related_name='moisture_deductions',
        help_text="Associated main deduction"
    )
    
    stack_no = models.IntegerField(
        validators=[MinValueValidator(1)],
        help_text="Stack number (1, 2, 3, etc.)"
    )
    
    moisture_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Moisture percentage for this stack"
    )
    
    remark = models.TextField(
        blank=True,
        help_text="Remarks for this moisture deduction"
    )
    
    deduction_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Deduction percentage for this moisture stack"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'moisture_deductions'
        verbose_name = 'Moisture Deduction'
        verbose_name_plural = 'Moisture Deductions'
        # Removed unique constraint to allow multiple entries with same stack_no
    
    def __str__(self):
        return f"Moisture Stack {self.stack_no} - {self.moisture_percentage}% - {self.deduction_percentage}%"


class BardanaDeduction(models.Model):
    """
    Bardana (bag) deduction details.
    """
    
    BAG_TYPES = [
        ('jute', 'Jute'),
        ('plastic', 'Plastic'),
        ('other', 'Other'),
    ]
    
    QUALITY_CHOICES = [
        ('good', 'Good'),
        ('average', 'Average'),
        ('poor', 'Poor'),
        ('damaged', 'Damaged'),
    ]
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    deduction = models.ForeignKey(
        WeightBridgeDeduction,
        on_delete=models.CASCADE,
        related_name='bardana_deductions',
        help_text="Associated main deduction"
    )
    
    number_of_bags = models.IntegerField(
        validators=[MinValueValidator(0)],
        help_text="Number of bags"
    )
    
    bag_type = models.CharField(
        max_length=20,
        choices=BAG_TYPES,
        help_text="Type of bag"
    )
    
    quality = models.CharField(
        max_length=20,
        choices=QUALITY_CHOICES,
        help_text="Quality of the bags"
    )
    
    remark = models.TextField(
        blank=True,
        help_text="Remarks for this bardana deduction"
    )
    
    deduction_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Deduction amount for this bardana entry"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'bardana_deductions'
        verbose_name = 'Bardana Deduction'
        verbose_name_plural = 'Bardana Deductions'
    
    def __str__(self):
        return f"Bardana {self.number_of_bags} {self.get_bag_type_display()} - {self.get_quality_display()} - ₹{self.deduction_amount}"


class ExtraDeduction(models.Model):
    """
    Extra deduction details for miscellaneous deductions.
    """
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    deduction = models.ForeignKey(
        WeightBridgeDeduction,
        on_delete=models.CASCADE,
        related_name='extra_deductions',
        help_text="Associated main deduction"
    )
    
    remark = models.TextField(
        help_text="Reason/description for this extra deduction"
    )
    
    deduction_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Deduction percentage for this extra deduction"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'extra_deductions'
        verbose_name = 'Extra Deduction'
        verbose_name_plural = 'Extra Deductions'
    
    def __str__(self):
        return f"Extra - {self.remark[:50]} - {self.deduction_percentage}%" 