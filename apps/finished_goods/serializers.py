from rest_framework import serializers
from decimal import Decimal
from django.core.validators import MinValueValidator
from django.utils import timezone
from .models import FinishedGoodsEntry
from apps.parties.models import Party


class FinishedGoodsEntrySerializer(serializers.ModelSerializer):
    """Serializer for FinishedGoodsEntry model (read operations)."""
    
    party_name = serializers.CharField(source='party.particulars', read_only=True)
    
    class Meta:
        model = FinishedGoodsEntry
        fields = [
            'entry_id',
            'vehicle_no',
            'empty_truck_weight',
            'entry_time',
            'is_loaded',
            'loaded_weight',
            'departure_time',
            'party',
            'party_name',
            'bill_weight',
            'bag_50kg_count',
            'bag_30kg_count',
            'bag_20kg_count',
            'empty_bags_weight',
            'net_weight',
            'variance',
            'bill_image_path',
            'bill_image_storage_type',
            'bilti_image_path',
            'bilti_image_storage_type',
            'created_at',
            'updated_at'
        ]
        read_only_fields = [
            'entry_id',
            'created_at',
            'updated_at',
            'departure_time',
            'empty_bags_weight',
            'net_weight',
            'variance',
            'bill_image_path',
            'bill_image_storage_type',
            'bilti_image_path',
            'bilti_image_storage_type'
        ]
    
    def validate_vehicle_no(self, value):
        """Validate vehicle number is not empty."""
        if not value or not value.strip():
            raise serializers.ValidationError("Vehicle number cannot be empty.")
        return value.strip().upper()
    
    def validate_empty_truck_weight(self, value):
        """Validate empty truck weight is positive."""
        if value is None:
            raise serializers.ValidationError("Empty truck weight is required.")
        if value <= Decimal('0.00'):
            raise serializers.ValidationError("Empty truck weight must be greater than 0.")
        return value


class FinishedGoodsEntryCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating new finished goods entries."""
    
    class Meta:
        model = FinishedGoodsEntry
        fields = ['vehicle_no', 'empty_truck_weight', 'entry_time']
    
    def validate_vehicle_no(self, value):
        """Validate vehicle number is not empty."""
        if not value or not value.strip():
            raise serializers.ValidationError("Vehicle number is required.")
        return value.strip().upper()
    
    def validate_empty_truck_weight(self, value):
        """Validate empty truck weight is positive."""
        if value is None:
            raise serializers.ValidationError("Empty truck weight is required.")
        if value <= Decimal('0.00'):
            raise serializers.ValidationError("Empty truck weight must be greater than 0.")
        return value


class FinishedGoodsEntryUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating finished goods entries."""
    
    class Meta:
        model = FinishedGoodsEntry
        fields = ['vehicle_no', 'empty_truck_weight', 'entry_time']
    
    def validate_vehicle_no(self, value):
        """Validate vehicle number is not empty."""
        if not value or not value.strip():
            raise serializers.ValidationError("Vehicle number cannot be empty.")
        return value.strip().upper()
    
    def validate_empty_truck_weight(self, value):
        """Validate empty truck weight is positive."""
        if value is None:
            raise serializers.ValidationError("Empty truck weight is required.")
        if value <= Decimal('0.00'):
            raise serializers.ValidationError("Empty truck weight must be greater than 0.")
        return value


class MarkLoadedSerializer(serializers.Serializer):
    """Serializer for marking a finished goods entry as loaded."""
    
    loaded_weight = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Weight of truck when it leaves with load"
    )
    
    def validate_loaded_weight(self, value):
        """Validate loaded weight is positive and greater than empty truck weight."""
        if value is None:
            raise serializers.ValidationError("Loaded weight is required.")
        if value <= Decimal('0.00'):
            raise serializers.ValidationError("Loaded weight must be greater than 0.")
        
        # Get the instance from context
        instance = self.context.get('instance')
        if instance and value <= instance.empty_truck_weight:
            raise serializers.ValidationError(
                f"Loaded weight ({value}) must be greater than empty truck weight ({instance.empty_truck_weight})."
            )
        
        return value


class FinishedGoodsTruckOutCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating detailed truck out records (updates existing entry)."""
    
    entry_id = serializers.UUIDField(help_text="ID of the entry to update with truck out details")
    
    class Meta:
        model = FinishedGoodsEntry
        fields = [
            'entry_id',
            'party',
            'loaded_weight',
            'bill_weight',
            'bag_50kg_count',
            'bag_30kg_count',
            'bag_20kg_count'
        ]
    
    def validate_entry_id(self, value):
        """Validate that entry exists and is not already loaded with details."""
        try:
            entry = FinishedGoodsEntry.objects.get(entry_id=value)
        except FinishedGoodsEntry.DoesNotExist:
            raise serializers.ValidationError(f"Entry with ID {value} does not exist.")
        
        # Check if entry already has detailed info
        if entry.party is not None:
            raise serializers.ValidationError(
                f"Entry {value} already has detailed truck out information."
            )
        
        # Check if entry is already loaded
        if entry.is_loaded:
            raise serializers.ValidationError(
                f"Entry {value} is already marked as loaded."
            )
        
        return value
    
    def validate_party(self, value):
        """Validate that party exists."""
        if not value:
            raise serializers.ValidationError("Party is required.")
        return value
    
    def validate_loaded_weight(self, value):
        """Validate loaded weight is positive."""
        if value is None:
            raise serializers.ValidationError("Loaded weight is required.")
        if value <= Decimal('0.00'):
            raise serializers.ValidationError("Loaded weight must be greater than 0.")
        return value
    
    def validate_bill_weight(self, value):
        """Validate bill weight is positive."""
        if value is None:
            raise serializers.ValidationError("Bill weight is required.")
        if value <= Decimal('0.00'):
            raise serializers.ValidationError("Bill weight must be greater than 0.")
        return value
    
    def validate(self, attrs):
        """Validate that loaded weight is greater than empty truck weight."""
        entry_id = attrs.get('entry_id')
        loaded_weight = attrs.get('loaded_weight')
        
        if entry_id and loaded_weight:
            try:
                entry = FinishedGoodsEntry.objects.get(entry_id=entry_id)
                if loaded_weight <= entry.empty_truck_weight:
                    raise serializers.ValidationError(
                        f"Loaded weight ({loaded_weight}) must be greater than empty truck weight ({entry.empty_truck_weight})."
                    )
            except FinishedGoodsEntry.DoesNotExist:
                pass  # Already validated in validate_entry_id
        
        return attrs
    
    def create(self, validated_data):
        """Update existing entry with truck out details."""
        entry_id = validated_data.pop('entry_id')
        entry = FinishedGoodsEntry.objects.get(entry_id=entry_id)
        
        # Update entry with truck out details
        entry.party = validated_data.get('party')
        entry.loaded_weight = validated_data.get('loaded_weight')
        entry.bill_weight = validated_data.get('bill_weight')
        entry.bag_50kg_count = validated_data.get('bag_50kg_count', 0)
        entry.bag_30kg_count = validated_data.get('bag_30kg_count', 0)
        entry.bag_20kg_count = validated_data.get('bag_20kg_count', 0)
        entry.is_loaded = True
        entry.departure_time = timezone.now()
        
        entry.save()
        return entry


class BillImageUploadSerializer(serializers.Serializer):
    """Serializer for uploading bill image."""
    
    bill_image = serializers.ImageField(
        required=True,
        help_text="Bill image file (JPG, PNG, or PDF)"
    )
    
    def validate_bill_image(self, value):
        """Validate bill image file."""
        if not value:
            raise serializers.ValidationError("Bill image is required.")
        
        # Check file extension
        valid_extensions = ['.jpg', '.jpeg', '.png', '.pdf']
        file_extension = value.name.lower().split('.')[-1] if '.' in value.name else ''
        
        if file_extension not in valid_extensions:
            raise serializers.ValidationError(
                f"Invalid file format. Only {', '.join(valid_extensions)} are supported."
            )
        
        # Check file size (max 10MB)
        max_size = 10 * 1024 * 1024  # 10MB
        if value.size > max_size:
            raise serializers.ValidationError(
                f"File size exceeds maximum allowed size of 10MB."
            )
        
        return value


class CompleteTruckOutSerializer(serializers.Serializer):
    """Serializer for completing truck out with all details and bill image."""
    
    entry_id = serializers.UUIDField(help_text="ID of the entry to update with truck out details")
    loaded_weight = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Weight of truck when it leaves with load"
    )
    party = serializers.UUIDField(help_text="Party UUID receiving the finished goods")
    bill_weight = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Bill weight"
    )
    total_bags = serializers.IntegerField(
        validators=[MinValueValidator(0)],
        help_text="Total number of bags"
    )
    bag_50kg_count = serializers.IntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        help_text="Number of 50kg bags"
    )
    bag_30kg_count = serializers.IntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        help_text="Number of 30kg bags"
    )
    bag_20kg_count = serializers.IntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        help_text="Number of 20kg bags"
    )
    bill_image = serializers.ImageField(
        required=True,
        help_text="Bill image file"
    )
    bilti_image = serializers.ImageField(
        required=False,
        allow_null=True,
        help_text="Bilti image file (optional)"
    )
    
    def validate_entry_id(self, value):
        """Validate that entry exists and is not already loaded."""
        try:
            entry = FinishedGoodsEntry.objects.get(entry_id=value)
        except FinishedGoodsEntry.DoesNotExist:
            raise serializers.ValidationError(f"Entry with ID {value} does not exist.")
        
        if entry.is_loaded:
            raise serializers.ValidationError(
                f"Entry {value} is already marked as loaded."
            )
        
        return value
    
    def validate_party(self, value):
        """Validate that party exists."""
        try:
            Party.objects.get(party_id=value)
        except Party.DoesNotExist:
            raise serializers.ValidationError(f"Party with ID {value} does not exist.")
        return value
    
    def validate_loaded_weight(self, value):
        """Validate loaded weight is positive."""
        if value is None:
            raise serializers.ValidationError("Loaded weight is required.")
        if value <= Decimal('0.00'):
            raise serializers.ValidationError("Loaded weight must be greater than 0.")
        return value
    
    def validate_bill_weight(self, value):
        """Validate bill weight is positive."""
        if value is None:
            raise serializers.ValidationError("Bill weight is required.")
        if value <= Decimal('0.00'):
            raise serializers.ValidationError("Bill weight must be greater than 0.")
        return value
    
    def validate_bill_image(self, value):
        """Validate bill image file."""
        if not value:
            raise serializers.ValidationError("Bill image is required.")
        
        # Check file extension
        valid_extensions = ['jpg', 'jpeg', 'png', 'pdf']
        file_extension = value.name.lower().split('.')[-1] if '.' in value.name else ''
        
        if file_extension not in valid_extensions:
            raise serializers.ValidationError(
                f"Invalid file format. Only {', '.join(valid_extensions)} are supported."
            )
        
        # Check file size (max 10MB)
        max_size = 10 * 1024 * 1024  # 10MB
        if value.size > max_size:
            raise serializers.ValidationError(
                f"File size exceeds maximum allowed size of 10MB."
            )
        
        return value
    
    def validate_bilti_image(self, value):
        """Validate bilti image file if provided."""
        if value is None:
            return value
        
        # Check file extension
        valid_extensions = ['jpg', 'jpeg', 'png', 'pdf']
        file_extension = value.name.lower().split('.')[-1] if '.' in value.name else ''
        
        if file_extension not in valid_extensions:
            raise serializers.ValidationError(
                f"Invalid file format. Only {', '.join(valid_extensions)} are supported."
            )
        
        # Check file size (max 10MB)
        max_size = 10 * 1024 * 1024  # 10MB
        if value.size > max_size:
            raise serializers.ValidationError(
                f"File size exceeds maximum allowed size of 10MB."
            )
        
        return value
    
    def validate(self, attrs):
        """Cross-field validation."""
        entry_id = attrs.get('entry_id')
        loaded_weight = attrs.get('loaded_weight')
        total_bags = attrs.get('total_bags')
        bag_50kg_count = attrs.get('bag_50kg_count', 0)
        bag_30kg_count = attrs.get('bag_30kg_count', 0)
        bag_20kg_count = attrs.get('bag_20kg_count', 0)
        
        # Validate loaded weight is greater than empty truck weight
        if entry_id and loaded_weight:
            try:
                entry = FinishedGoodsEntry.objects.get(entry_id=entry_id)
                if loaded_weight <= entry.empty_truck_weight:
                    raise serializers.ValidationError({
                        'loaded_weight': f"Loaded weight ({loaded_weight}) must be greater than empty truck weight ({entry.empty_truck_weight})."
                    })
            except FinishedGoodsEntry.DoesNotExist:
                pass
        
        # Validate total bags matches individual bag counts
        calculated_total = bag_50kg_count + bag_30kg_count + bag_20kg_count
        if total_bags != calculated_total:
            raise serializers.ValidationError({
                'total_bags': f"Total bags ({total_bags}) must equal sum of individual bag counts ({calculated_total})."
            })
        
        return attrs

