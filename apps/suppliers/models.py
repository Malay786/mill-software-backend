import uuid
from django.db import models
from django.core.validators import RegexValidator


class Supplier(models.Model):
    """
    Supplier model based on Agra Rollers schema.
    Represents suppliers who provide products to the company.
    """
    
    # Primary key
    supplier_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    # Supplier information
    name = models.CharField(
        max_length=150,
        unique=True,
        db_index=True,
        help_text="Supplier company name"
    )
    
    license_no = models.CharField(
        max_length=50,
        unique=True,
        db_index=True,
        help_text="Supplier license number"
    )
    
    gst_no = models.CharField(
        max_length=50,
        blank=True,
        unique=True,
        null=True,
        db_index=True,
        help_text="GST registration number (must be unique)"
    )
    
    mandi_samiti_name = models.CharField(
        max_length=150,
        blank=True,
        unique=True,
        null=True,
        db_index=True,
        help_text="Mandi Samiti name (must be unique)"
    )
    
    address = models.TextField(
        blank=True,
        help_text="Complete address of the supplier"
    )
    
    # Phone number with validation for Indian numbers
    phone_regex = RegexValidator(
        regex=r'^(\+91[\-\s]?)?[6-9]\d{9}$',
        message="Phone number must be a valid Indian number. Format: '+91XXXXXXXXXX' or 'XXXXXXXXXX' (10 digits starting with 6-9)."
    )
    phone = models.CharField(
        validators=[phone_regex],
        max_length=20,
        blank=True,
        help_text="Contact phone number"
    )
    
    # Timestamps
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Supplier registration timestamp"
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="Last update timestamp"
    )
    
    class Meta:
        db_table = 'suppliers'
        verbose_name = 'Supplier'
        verbose_name_plural = 'Suppliers'
        ordering = ['name']
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['license_no']),
            models.Index(fields=['gst_no']),
            models.Index(fields=['mandi_samiti_name']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.license_no})" 