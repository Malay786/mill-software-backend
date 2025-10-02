import uuid
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.core.validators import RegexValidator, MinValueValidator
from decimal import Decimal


class UserManager(BaseUserManager):
    """
    Custom user manager for User model that uses email as unique identifier
    """
    def create_user(self, email, name, password=None, **extra_fields):
        """Create and return a regular User with email and password."""
        if not email:
            raise ValueError('The Email field must be set')
        if not name:
            raise ValueError('The Name field must be set')
        
        email = self.normalize_email(email)
        user = self.model(email=email, name=name, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, email, name, password=None, **extra_fields):
        """Create and return a superuser with email and password."""
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', 'ADMIN')
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')
        
        return self.create_user(email, name, password, **extra_fields)


class User(AbstractUser):
    """
    Custom User model based on Agra Rollers schema.
    Extends Django's AbstractUser to include additional fields.
    """
    
    # User Roles as per the schema
    class UserRole(models.TextChoices):
        ADMIN = 'ADMIN', 'Admin'
        WEIGHT_OPERATOR = 'WEIGHT_OPERATOR', 'Weight Operator'
        ACCOUNTANT = 'ACCOUNTANT', 'Accountant'
        BROKER = 'BROKER', 'Broker'
    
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
        default=UserRole.WEIGHT_OPERATOR,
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
    
    # Custom manager
    objects = UserManager()
    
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
    def is_accountant(self):
        """Check if user is an accountant."""
        return self.role == self.UserRole.ACCOUNTANT
    
    @property
    def is_broker(self):
        """Check if user is a broker."""
        return self.role == self.UserRole.BROKER
    
    def save(self, *args, **kwargs):
        """Override save to auto-create Broker record for broker users."""
        is_new = self.pk is None
        super().save(*args, **kwargs)
        
        # Auto-create Broker record for new broker users
        if is_new and self.role == self.UserRole.BROKER:
            Broker.objects.create(
                user=self,
                name=self.name,
                cd1_percentage=Decimal('0.00'),  # Default CD1 percentage
                dalali_factor=Decimal('6.00')    # Default dalali factor
            )


class Broker(models.Model):
    """
    Broker model that is auto-generated when a broker user is created.
    Contains broker-specific information and CD1 percentage.
    """
    
    broker_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='broker_profile',
        help_text="Associated user account"
    )
    
    name = models.CharField(
        max_length=100,
        help_text="Broker name"
    )
    
    cd1_percentage = models.DecimalField(
        max_digits=10,
        decimal_places=6,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="CD1 percentage for this broker (up to 6 decimal places)"
    )
    
    dalali_factor = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('6.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Dalali factor for this broker (default: 6.00)"
    )
    
    bank_commission_factor = models.DecimalField(
        max_digits=10,
        decimal_places=6,
        default=Decimal('0.001750'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Bank commission factor for this broker (up to 6 decimal places, default: 0.175)"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'brokers'
        verbose_name = 'Broker'
        verbose_name_plural = 'Brokers'
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} - CD1: {self.cd1_percentage}% - Bank: {self.bank_commission_factor}" 