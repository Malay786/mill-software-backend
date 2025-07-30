import uuid
from django.db import models


class Product(models.Model):
    """
    Product model based on Agra Rollers schema.
    Represents products that can be ordered from suppliers.
    """
    
    # Primary key
    product_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    # Product information
    name = models.CharField(
        max_length=100,
        unique=True,
        db_index=True,
        help_text="Product name"
    )
    
    hsn_code = models.CharField(
        max_length=50,
        db_index=True,
        help_text="HSN (Harmonized System of Nomenclature) code"
    )
    
    # Timestamps
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Product creation timestamp"
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="Last update timestamp"
    )
    
    class Meta:
        db_table = 'products'
        verbose_name = 'Product'
        verbose_name_plural = 'Products'
        ordering = ['name']
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['hsn_code']),
        ]
    
    def __str__(self):
        return f"{self.name} (HSN: {self.hsn_code})" 