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