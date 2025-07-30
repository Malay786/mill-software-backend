import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import RegexValidator


class User(AbstractUser):
    """
    Custom User model based on Agra Rollers schema.
    Extends Django's AbstractUser to include additional fields.
    """
    
    # User Roles as per the schema
    class UserRole(models.TextChoices):
        ADMIN = 'ADMIN', 'Admin'
        WEIGHT_OPERATOR = 'WEIGHT_OPERATOR', 'Weight Operator'
        DATA_ENTRY = 'DATA_ENTRY', 'Data Entry'
        ACCOUNTANT = 'ACCOUNTANT', 'Accountant'
        SUPERVISOR = 'SUPERVISOR', 'Supervisor'
        SUPPLIER = 'SUPPLIER', 'Supplier'
    
    # Custom UUID primary key
    user_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    # Override username to use email as the unique identifier
    username = None
    
    # User Information
    name = models.CharField(
        max_length=100,
        help_text="Full name of the user"
    )
    
    email = models.EmailField(
        max_length=100,
        unique=True,
        db_index=True,
        help_text="Unique email address"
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
        db_index=True,
        help_text="Contact phone number"
    )
    
    # User role
    role = models.CharField(
        max_length=20,
        choices=UserRole.choices,
        default=UserRole.DATA_ENTRY,
        help_text="User role in the system"
    )
    
    # Timestamps
    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        help_text="Account creation timestamp"
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="Last update timestamp"
    )
    
    # Use email as the unique identifier for authentication
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['name']
    
    class Meta:
        db_table = 'users'
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['phone']),
            models.Index(fields=['created_at']),
            models.Index(fields=['role']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.email})"
    
    def get_full_name(self):
        """Return the full name for the user."""
        return self.name
    
    def get_short_name(self):
        """Return the short name for the user."""
        return self.name.split()[0] if self.name else self.email
    
    @property
    def is_admin(self):
        """Check if user is an admin."""
        return self.role == self.UserRole.ADMIN
    
    @property
    def is_weight_operator(self):
        """Check if user is a weight operator."""
        return self.role == self.UserRole.WEIGHT_OPERATOR
    
    @property
    def is_supplier(self):
        """Check if user is a supplier."""
        return self.role == self.UserRole.SUPPLIER 