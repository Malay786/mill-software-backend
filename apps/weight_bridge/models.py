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
        help_text="Tare weight of empty vehicle"
    )
    
    net_weight = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Net weight of cargo (gross - tare)"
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
        self.net_weight = self.gross_weight - self.tare_weight
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"Vehicle {self.vehicle_no} - {self.supplier.name} ({self.entry_time.strftime('%Y-%m-%d %H:%M')})"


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
    Deduction details for a weight bridge entry.
    Contains all deduction calculations including dalali, labour, TDS, and CD1%.
    """
    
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
    
    # Quality parameters
    protein_content = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Protein content percentage"
    )
    
    moisture_content = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Moisture content percentage"
    )
    
    moisture_deduction_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Deduction percentage applied for moisture"
    )
    
    moisture_deduction_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Total moisture deduction amount"
    )
    
    hecto_litre_weight = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Hecto litre weight (deci)"
    )
    
    # Bardana details
    jute_bags_count = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        help_text="Number of jute bags"
    )
    
    plastic_bags_count = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        help_text="Number of plastic bags"
    )
    
    total_bags = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        help_text="Total number of bags"
    )
    
    bardana_deduction_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Total bardana deduction amount"
    )
    
    # Broker and status fields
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
    
    # Calculated deduction amounts
    dalali_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Dalali amount (if broker != V, then dalali_factor * bill_weight rounded up)"
    )
    
    labour_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Labour amount (dalali_factor * bill_weight rounded up)"
    )
    
    tds_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="TDS amount (5% if INOP, 0.1% if OP, rounded to 0)"
    )
    
    cd1_percentage_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="CD1% amount (1% if broker = V, else 0, rounded to 0)"
    )
    
    # Total calculations
    total_deduction_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Total deduction amount (excluding TDS and CD1%)"
    )
    
    final_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Final amount: original_amount - total_deduction - TDS + CD1%"
    )
    
    # Review and remarks
    moisture_remark = models.TextField(
        blank=True,
        help_text="Operator remarks for moisture deductions"
    )
    
    bardana_remark = models.TextField(
        blank=True,
        help_text="Operator remarks for bardana deductions"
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
    
    def calculate_deductions(self):
        """Calculate all deductions and final amount."""
        # Calculate total bags
        self.total_bags = self.jute_bags_count + self.plastic_bags_count
        
        # Calculate moisture deduction (placeholder - you can add moisture config logic here)
        if self.moisture_content and self.weight_entry.net_weight:
            # This is a placeholder - you can implement moisture deduction logic
            self.moisture_deduction_amount = Decimal('0.00')
        else:
            self.moisture_deduction_amount = Decimal('0.00')
        
        # Calculate bardana deduction (placeholder - you can add bardana config logic here)
        self.bardana_deduction_amount = Decimal('0.00')
        
        # Get dalali factor from config or use default
        try:
            config = DeductionConfig.objects.filter(
                broker=self.broker,
                op_inop=self.op_inop,
                up_oup=self.up_oup,
                is_active=True
            ).first()
            dalali_factor = config.dalali_factor if config else Decimal('6.00')
        except:
            dalali_factor = Decimal('6.00')
        
        # Calculate dalali amount
        if self.broker.lower() != 'v':
            # dalali = dalali_factor * bill_weight (round up)
            self.dalali_amount = math.ceil(dalali_factor * self.weight_entry.net_weight)
        else:
            self.dalali_amount = Decimal('0.00')
        
        # Calculate labour amount
        # labour = dalali_factor * bill_weight (round up)
        self.labour_amount = math.ceil(dalali_factor * self.weight_entry.net_weight)
        
        # Calculate TDS amount
        if self.op_inop.lower() == 'inop':
            # TDS = 5% of bill amount
            self.tds_amount = math.floor(self.weight_entry.total_amt * Decimal('5') / Decimal('100'))
        else:
            # TDS = 0.1% of bill amount
            self.tds_amount = math.floor(self.weight_entry.total_amt * Decimal('0.1') / Decimal('100'))
        
        # Calculate CD1% amount
        if self.broker.lower() == 'v':
            # CD1% = 1% of final amount (G7 in your formula)
            # Assuming G7 is the final amount before CD1% deduction
            amount_before_cd1 = self.weight_entry.total_amt - (
                self.moisture_deduction_amount + 
                self.bardana_deduction_amount + 
                self.dalali_amount + 
                self.labour_amount + 
                self.tds_amount
            )
            self.cd1_percentage_amount = math.floor(amount_before_cd1 * Decimal('1') / Decimal('100'))
        else:
            self.cd1_percentage_amount = Decimal('0.00')
        
        # Calculate total deduction (excluding TDS and CD1%)
        self.total_deduction_amount = (
            self.moisture_deduction_amount +
            self.bardana_deduction_amount +
            self.dalali_amount +
            self.labour_amount
        )
        
        # Calculate final amount: original_amount - total_deduction - TDS + CD1%
        self.final_amount = (
            self.weight_entry.total_amt - 
            self.total_deduction_amount - 
            self.tds_amount + 
            self.cd1_percentage_amount
        ) 