import uuid
from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal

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


class MoistureDeductionConfig(models.Model):
    """
    Configuration for moisture-based deductions.
    Admin sets different moisture percentage ranges and their deduction percentages.
    """
    
    config_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    min_moisture = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Minimum moisture percentage for this range"
    )
    
    max_moisture = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Maximum moisture percentage for this range"
    )
    
    deduction_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Deduction percentage for this moisture range"
    )
    
    description = models.CharField(
        max_length=200,
        help_text="Description of this moisture range"
    )
    
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this configuration is active"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'moisture_deduction_configs'
        verbose_name = 'Moisture Deduction Configuration'
        verbose_name_plural = 'Moisture Deduction Configurations'
        ordering = ['min_moisture']
        unique_together = ['min_moisture', 'max_moisture']
    
    def __str__(self):
        return f"{self.min_moisture}% - {self.max_moisture}% ({self.deduction_percentage}% deduction)"


class BardanaDeductionConfig(models.Model):
    """
    Configuration for bardana (packaging) deductions.
    Admin sets deduction rates for different types of bardana.
    """
    
    BARDANA_TYPES = [
        ('jute', 'Jute'),
        ('plastic', 'Plastic'),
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
    
    deduction_per_bag = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Deduction amount per bag in rupees"
    )
    
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this configuration is active"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'bardana_deduction_configs'
        verbose_name = 'Bardana Deduction Configuration'
        verbose_name_plural = 'Bardana Deduction Configurations'
        unique_together = ['bardana_type']
    
    def __str__(self):
        return f"{self.get_bardana_type_display()} - ₹{self.deduction_per_bag} per bag"


class WeightBridgeDeduction(models.Model):
    """
    Deduction details for a weight bridge entry.
    Contains moisture and bardana deductions.
    """
    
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
    
    # Protein content
    protein_content = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Protein content percentage"
    )
    
    # Moisture details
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
    
    # Hecto litre weight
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
    
    jute_deduction_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Total jute bag deduction amount"
    )
    
    plastic_deduction_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Total plastic bag deduction amount"
    )
    
    # Total calculations
    total_bags = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        help_text="Total number of bags"
    )
    
    total_deduction_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Total deduction amount"
    )
    
    final_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Final amount after deductions"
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
        
        # Calculate moisture deduction
        if self.moisture_content and self.weight_entry.net_weight:
            # Find applicable moisture config
            try:
                moisture_config = MoistureDeductionConfig.objects.filter(
                    min_moisture__lte=self.moisture_content,
                    max_moisture__gte=self.moisture_content,
                    is_active=True
                ).first()
                
                if moisture_config:
                    self.moisture_deduction_percentage = moisture_config.deduction_percentage
                    self.moisture_deduction_amount = (
                        self.weight_entry.net_weight * 
                        self.moisture_deduction_percentage / 100
                    )
                else:
                    self.moisture_deduction_percentage = Decimal('0.00')
                    self.moisture_deduction_amount = Decimal('0.00')
            except MoistureDeductionConfig.DoesNotExist:
                self.moisture_deduction_percentage = Decimal('0.00')
                self.moisture_deduction_amount = Decimal('0.00')
        else:
            self.moisture_deduction_percentage = Decimal('0.00')
            self.moisture_deduction_amount = Decimal('0.00')
        
        # Calculate bardana deductions
        try:
            jute_config = BardanaDeductionConfig.objects.filter(
                bardana_type='jute',
                is_active=True
            ).first()
            if jute_config:
                self.jute_deduction_amount = self.jute_bags_count * jute_config.deduction_per_bag
            else:
                self.jute_deduction_amount = Decimal('0.00')
        except BardanaDeductionConfig.DoesNotExist:
            self.jute_deduction_amount = Decimal('0.00')
        
        try:
            plastic_config = BardanaDeductionConfig.objects.filter(
                bardana_type='plastic',
                is_active=True
            ).first()
            if plastic_config:
                self.plastic_deduction_amount = self.plastic_bags_count * plastic_config.deduction_per_bag
            else:
                self.plastic_deduction_amount = Decimal('0.00')
        except BardanaDeductionConfig.DoesNotExist:
            self.plastic_deduction_amount = Decimal('0.00')
        
        # Calculate total deduction
        self.total_deduction_amount = (
            self.moisture_deduction_amount +
            self.jute_deduction_amount +
            self.plastic_deduction_amount
        )
        
        # Calculate final amount
        self.final_amount = self.weight_entry.total_amt - self.total_deduction_amount 