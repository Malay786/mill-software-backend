import uuid
from django.db import models


class Party(models.Model):
    """
    Party master list model.
    Represents all parties (suppliers, customers, etc.) with complete registration details.
    """
    
    # Registration Type Choices
    REGISTRATION_TYPE_CHOICES = [
        ('REGULAR', 'Regular'),
        ('UNREGISTERED_CONSUMER', 'Unregistered/Consumer'),
        ('ECOMMERCE_OPERATOR', 'e-Commerce Operator'),
    ]
    
    # Primary key
    party_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    # Particulars (Party name/details)
    particulars = models.CharField(
        max_length=200,
        db_index=True,
        help_text="Party name or particulars"
    )
    
    # Address
    address = models.TextField(
        help_text="Complete address of the party"
    )
    
    # State
    state = models.CharField(
        max_length=100,
        db_index=True,
        help_text="State where the party is located"
    )
    
    # Country
    country = models.CharField(
        max_length=100,
        default='India',
        db_index=True,
        help_text="Country where the party is located"
    )
    
    # Registration Type
    registration_type = models.CharField(
        max_length=25,
        choices=REGISTRATION_TYPE_CHOICES,
        default='REGULAR',
        db_index=True,
        help_text="Type of registration (Regular, UNREGISTERED/Consumer, e-Commerce Operator)"
    )
    
    # GSTIN/UIN
    gstin_uin = models.CharField(
        max_length=15,
        blank=True,
        null=True,
        unique=True,
        db_index=True,
        help_text="GSTIN or UIN number (15 characters for GSTIN)"
    )
    
    # PAN/IT No.
    pan_it_no = models.CharField(
        max_length=10,
        blank=True,
        null=True,
        db_index=True,
        help_text="PAN or Income Tax number (10 characters)"
    )
    
    # Timestamps
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Party registration timestamp"
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="Last update timestamp"
    )
    
    class Meta:
        db_table = 'parties'
        verbose_name = 'Party'
        verbose_name_plural = 'Parties'
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['particulars']),
            models.Index(fields=['state']),
            models.Index(fields=['country']),
            models.Index(fields=['registration_type']),
            models.Index(fields=['gstin_uin']),
            models.Index(fields=['pan_it_no']),
        ]
    
    def __str__(self):
        return self.particulars

