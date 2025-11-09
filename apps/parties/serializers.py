from rest_framework import serializers
from .models import Party


class PartySerializer(serializers.ModelSerializer):
    """
    Serializer for Party model with full CRUD operations.
    """
    
    class Meta:
        model = Party
        fields = [
            'party_id',
            'particulars',
            'address',
            'state',
            'country',
            'registration_type',
            'gstin_uin',
            'pan_it_no',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['party_id', 'created_at', 'updated_at']
    
    def validate_particulars(self, value):
        """Validate particulars is not empty and properly formatted."""
        if not value or not value.strip():
            raise serializers.ValidationError("Particulars cannot be empty.")
        return value.strip()
    
    def validate_address(self, value):
        """Validate address is not empty."""
        if not value or not value.strip():
            raise serializers.ValidationError("Address cannot be empty.")
        return value.strip()
    
    def validate_state(self, value):
        """Validate state is not empty."""
        if not value or not value.strip():
            raise serializers.ValidationError("State cannot be empty.")
        return value.strip()
    
    def validate_gstin_uin(self, value):
        """Validate GSTIN/UIN format and uniqueness if provided."""
        if value and len(value.strip()) > 0:
            gstin_value = value.strip().upper()
            
            # Validate GSTIN format (15 characters, alphanumeric)
            if len(gstin_value) != 15:
                raise serializers.ValidationError("GSTIN/UIN must be exactly 15 characters.")
            
            if not gstin_value.isalnum():
                raise serializers.ValidationError("GSTIN/UIN must contain only alphanumeric characters.")
            
            # Check for uniqueness during updates
            if self.instance and self.instance.gstin_uin == gstin_value:
                return gstin_value
                
            if Party.objects.filter(gstin_uin=gstin_value).exists():
                raise serializers.ValidationError("Party with this GSTIN/UIN already exists.")
            
            return gstin_value
        return None  # Return None for empty strings to save as NULL
    
    def validate_pan_it_no(self, value):
        """Validate PAN/IT number format if provided."""
        if value and len(value.strip()) > 0:
            pan_value = value.strip().upper()
            
            # Validate PAN format (10 characters, alphanumeric)
            if len(pan_value) != 10:
                raise serializers.ValidationError("PAN/IT number must be exactly 10 characters.")
            
            if not pan_value.isalnum():
                raise serializers.ValidationError("PAN/IT number must contain only alphanumeric characters.")
            
            return pan_value
        return None  # Return None for empty strings to save as NULL


class PartyCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating new parties with validation.
    """
    
    class Meta:
        model = Party
        fields = [
            'particulars',
            'address',
            'state',
            'country',
            'registration_type',
            'gstin_uin',
            'pan_it_no'
        ]
    
    def validate_particulars(self, value):
        """Validate particulars is not empty."""
        if not value or not value.strip():
            raise serializers.ValidationError("Particulars is required.")
        return value.strip()
    
    def validate_address(self, value):
        """Validate address is not empty."""
        if not value or not value.strip():
            raise serializers.ValidationError("Address is required.")
        return value.strip()
    
    def validate_state(self, value):
        """Validate state is not empty."""
        if not value or not value.strip():
            raise serializers.ValidationError("State is required.")
        return value.strip()
    
    def validate_gstin_uin(self, value):
        """Validate GSTIN/UIN format and uniqueness during creation."""
        if value and len(value.strip()) > 0:
            gstin_value = value.strip().upper()
            
            if len(gstin_value) != 15:
                raise serializers.ValidationError("GSTIN/UIN must be exactly 15 characters.")
            
            if not gstin_value.isalnum():
                raise serializers.ValidationError("GSTIN/UIN must contain only alphanumeric characters.")
            
            if Party.objects.filter(gstin_uin=gstin_value).exists():
                raise serializers.ValidationError("Party with this GSTIN/UIN already exists.")
            
            return gstin_value
        return None
    
    def validate_pan_it_no(self, value):
        """Validate PAN/IT number format during creation."""
        if value and len(value.strip()) > 0:
            pan_value = value.strip().upper()
            
            if len(pan_value) != 10:
                raise serializers.ValidationError("PAN/IT number must be exactly 10 characters.")
            
            if not pan_value.isalnum():
                raise serializers.ValidationError("PAN/IT number must contain only alphanumeric characters.")
            
            return pan_value
        return None


class PartyUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating parties with partial validation.
    """
    
    class Meta:
        model = Party
        fields = [
            'particulars',
            'address',
            'state',
            'country',
            'registration_type',
            'gstin_uin',
            'pan_it_no'
        ]
    
    def validate_particulars(self, value):
        """Validate particulars is not empty during update."""
        if not value or not value.strip():
            raise serializers.ValidationError("Particulars cannot be empty.")
        return value.strip()
    
    def validate_address(self, value):
        """Validate address is not empty during update."""
        if not value or not value.strip():
            raise serializers.ValidationError("Address cannot be empty.")
        return value.strip()
    
    def validate_state(self, value):
        """Validate state is not empty during update."""
        if not value or not value.strip():
            raise serializers.ValidationError("State cannot be empty.")
        return value.strip()
    
    def validate_gstin_uin(self, value):
        """Validate GSTIN/UIN format and uniqueness during update."""
        if value and len(value.strip()) > 0:
            gstin_value = value.strip().upper()
            
            if len(gstin_value) != 15:
                raise serializers.ValidationError("GSTIN/UIN must be exactly 15 characters.")
            
            if not gstin_value.isalnum():
                raise serializers.ValidationError("GSTIN/UIN must contain only alphanumeric characters.")
            
            # Exclude current instance from uniqueness check
            if self.instance and self.instance.gstin_uin == gstin_value:
                return gstin_value
                
            if Party.objects.filter(gstin_uin=gstin_value).exists():
                raise serializers.ValidationError("Party with this GSTIN/UIN already exists.")
            
            return gstin_value
        return None
    
    def validate_pan_it_no(self, value):
        """Validate PAN/IT number format during update."""
        if value and len(value.strip()) > 0:
            pan_value = value.strip().upper()
            
            if len(pan_value) != 10:
                raise serializers.ValidationError("PAN/IT number must be exactly 10 characters.")
            
            if not pan_value.isalnum():
                raise serializers.ValidationError("PAN/IT number must contain only alphanumeric characters.")
            
            return pan_value
        return None


class PartyDropdownSerializer(serializers.ModelSerializer):
    """
    Minimal serializer for dropdown/select options.
    """
    
    class Meta:
        model = Party
        fields = ['party_id', 'particulars', 'gstin_uin']

