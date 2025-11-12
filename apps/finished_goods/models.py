import uuid
from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone
from decimal import Decimal
from apps.parties.models import Party


class FinishedGoodsEntry(models.Model):
    """
    Unified Finished Goods Entry model.
    Tracks trucks arriving empty and can optionally include detailed shipping information.
    Supports both simple (mark as loaded) and detailed (with party, bags, bill) workflows.
    """
    
    # Bag weight constants (in kg)
    BAG_50KG_EMPTY_WEIGHT = Decimal('0.080')  # 80gm = 0.080kg
    BAG_30KG_EMPTY_WEIGHT = Decimal('0.070')  # 70gm = 0.070kg
    BAG_20KG_EMPTY_WEIGHT = Decimal('0.060')  # 60gm = 0.060kg
    
    # Primary key
    entry_id = models.UUIDField(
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
    
    # Empty truck weight (tare weight when truck arrives empty)
    empty_truck_weight = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Weight of empty truck when it arrives"
    )
    
    # Entry timestamp
    entry_time = models.DateTimeField(
        db_index=True,
        default=timezone.now,
        help_text="Time when truck entry was recorded"
    )
    
    # Status
    is_loaded = models.BooleanField(
        default=False,
        db_index=True,
        help_text="Whether the truck has been loaded and departed"
    )
    
    # Loaded weight (set when truck leaves with load)
    loaded_weight = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        null=True,
        blank=True,
        help_text="Weight of truck when it leaves with load"
    )
    
    # Departure timestamp
    departure_time = models.DateTimeField(
        null=True,
        blank=True,
        db_index=True,
        help_text="Time when truck departed with load"
    )
    
    # Detailed shipping information (nullable - only for detailed workflow)
    party = models.ForeignKey(
        Party,
        on_delete=models.PROTECT,
        related_name='finished_goods_entries',
        db_index=True,
        null=True,
        blank=True,
        help_text="Party receiving the finished goods (for detailed workflow)"
    )
    
    bill_weight = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        null=True,
        blank=True,
        help_text="Bill weight (manual entry, for detailed workflow)"
    )
    
    # Bag information
    bag_50kg_count = models.PositiveIntegerField(
        default=0,
        help_text="Number of 50kg bags"
    )
    
    bag_30kg_count = models.PositiveIntegerField(
        default=0,
        help_text="Number of 30kg bags"
    )
    
    bag_20kg_count = models.PositiveIntegerField(
        default=0,
        help_text="Number of 20kg bags"
    )
    
    # Calculated fields
    empty_bags_weight = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        default=Decimal('0.000'),
        help_text="Total weight of all empty bags (calculated)"
    )
    
    net_weight = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Net weight = Loaded Weight - Empty Truck Weight - Empty Bags Weight"
    )
    
    variance = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Variance = Net Weight - Bill Weight"
    )
    
    # Bill image storage
    bill_image_path = models.CharField(
        max_length=500,
        blank=True,
        null=True,
        help_text="Path to bill image in S3 or local storage"
    )
    
    bill_image_storage_type = models.CharField(
        max_length=10,
        choices=[('s3', 'S3'), ('local', 'Local')],
        default='local',
        help_text="Storage type for bill image"
    )
    
    # Bilti image storage
    bilti_image_path = models.CharField(
        max_length=500,
        blank=True,
        null=True,
        help_text="Path to bilti image in S3 or local storage"
    )
    
    bilti_image_storage_type = models.CharField(
        max_length=10,
        choices=[('s3', 'S3'), ('local', 'Local')],
        default='local',
        help_text="Storage type for bilti image"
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
        db_table = 'finished_goods_entries'
        verbose_name = 'Finished Goods Entry'
        verbose_name_plural = 'Finished Goods Entries'
        ordering = ['-entry_time']
        indexes = [
            models.Index(fields=['vehicle_no']),
            models.Index(fields=['entry_time']),
            models.Index(fields=['is_loaded']),
            models.Index(fields=['departure_time']),
            models.Index(fields=['party']),
        ]
    
    def __str__(self):
        status = "Loaded" if self.is_loaded else "Pending"
        if self.party:
            return f"Finished Goods - Vehicle {self.vehicle_no} - Party: {self.party.particulars} ({self.entry_time.strftime('%Y-%m-%d %H:%M')}) - {status}"
        return f"Finished Goods - Vehicle {self.vehicle_no} ({self.entry_time.strftime('%Y-%m-%d %H:%M')}) - {status}"
    
    def calculate_empty_bags_weight(self):
        """Calculate total weight of all empty bags."""
        total = (
            Decimal(self.bag_50kg_count) * self.BAG_50KG_EMPTY_WEIGHT +
            Decimal(self.bag_30kg_count) * self.BAG_30KG_EMPTY_WEIGHT +
            Decimal(self.bag_20kg_count) * self.BAG_20KG_EMPTY_WEIGHT
        )
        return total
    
    def calculate_net_weight(self):
        """Calculate net weight = Loaded Weight - Empty Truck Weight - Empty Bags Weight."""
        if not self.loaded_weight:
            return None
        empty_bags = self.calculate_empty_bags_weight()
        net = self.loaded_weight - self.empty_truck_weight - empty_bags
        return net
    
    def calculate_variance(self):
        """Calculate variance = Net Weight - Bill Weight."""
        if not self.net_weight or not self.bill_weight:
            return None
        variance = self.net_weight - self.bill_weight
        return variance
    
    def save(self, *args, **kwargs):
        """Override save to calculate empty_bags_weight, net_weight, and variance when applicable."""
        # Always calculate empty bags weight
        self.empty_bags_weight = self.calculate_empty_bags_weight()
        
        # Calculate net weight and variance only if detailed info is present
        if self.loaded_weight:
            self.net_weight = self.calculate_net_weight()
            if self.bill_weight:
                self.variance = self.calculate_variance()
        
        super().save(*args, **kwargs)

