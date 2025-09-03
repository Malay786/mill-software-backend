from rest_framework import serializers
from .models import Supplier


class SupplierSerializer(serializers.ModelSerializer):
    """
    Serializer for Supplier model with full CRUD operations.
    """
    
    class Meta:
        model = Supplier
        fields = [
            'supplier_id',
            'name',
            'license_no',
            'gst_no',
            'mandi_samiti_name',
            'address',
            'phone',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['supplier_id', 'created_at', 'updated_at']
    
    def validate_name(self, value):
        """Validate supplier name is not empty and properly formatted."""
        if not value or not value.strip():
            raise serializers.ValidationError("Supplier name cannot be empty.")
        return value.strip()
    
    def validate_license_no(self, value):
        """Validate license number format and uniqueness."""
        if not value or not value.strip():
            raise serializers.ValidationError("License number is required.")
        
        # Check for uniqueness during updates
        if self.instance and self.instance.license_no == value:
            return value
            
        if Supplier.objects.filter(license_no=value).exists():
            raise serializers.ValidationError("Supplier with this license number already exists.")
        
        return value.strip()
    
    def validate_gst_no(self, value):
        """Validate GST number format and uniqueness if provided."""
        if value and len(value.strip()) > 0:
            # Basic GST number validation (15 characters)
            gst_value = value.strip().upper()
            if len(gst_value) != 15:
                raise serializers.ValidationError("GST number must be exactly 15 characters.")
            
            # Check for uniqueness during updates
            if self.instance and self.instance.gst_no == gst_value:
                return gst_value
                
            if Supplier.objects.filter(gst_no=gst_value).exists():
                raise serializers.ValidationError("Supplier with this GST number already exists.")
            
            return gst_value
        return None  # Return None for empty strings to save as NULL
    
    def validate_mandi_samiti_name(self, value):
        """Validate Mandi Samiti name uniqueness if provided."""
        if value and len(value.strip()) > 0:
            mandi_value = value.strip()
            
            # Check for uniqueness during updates
            if self.instance and self.instance.mandi_samiti_name == mandi_value:
                return mandi_value
                
            if Supplier.objects.filter(mandi_samiti_name=mandi_value).exists():
                raise serializers.ValidationError("Supplier with this Mandi Samiti name already exists.")
            
            return mandi_value
        return None  # Return None for empty strings to save as NULL


class SupplierDropdownSerializer(serializers.ModelSerializer):
    """
    Minimal serializer for dropdown/select options.
    """
    
    class Meta:
        model = Supplier
        fields = ['supplier_id', 'name', 'license_no']


class SupplierCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating new suppliers with validation.
    """
    
    class Meta:
        model = Supplier
        fields = [
            'name',
            'license_no',
            'gst_no',
            'mandi_samiti_name',
            'address',
            'phone'
        ]
    
    def validate_name(self, value):
        """Validate supplier name uniqueness."""
        if not value or not value.strip():
            raise serializers.ValidationError("Supplier name is required.")
        
        name_value = value.strip()
        if Supplier.objects.filter(name__iexact=name_value).exists():
            raise serializers.ValidationError("Supplier with this name already exists.")
        
        return name_value
    
    def validate_license_no(self, value):
        """Validate license number uniqueness."""
        if not value or not value.strip():
            raise serializers.ValidationError("License number is required.")
        
        license_value = value.strip()
        if Supplier.objects.filter(license_no=license_value).exists():
            raise serializers.ValidationError("Supplier with this license number already exists.")
        
        return license_value
    
    def validate_gst_no(self, value):
        """Validate GST number format and uniqueness during creation."""
        if value and len(value.strip()) > 0:
            gst_value = value.strip().upper()
            if len(gst_value) != 15:
                raise serializers.ValidationError("GST number must be exactly 15 characters.")
            
            if Supplier.objects.filter(gst_no=gst_value).exists():
                raise serializers.ValidationError("Supplier with this GST number already exists.")
            
            return gst_value
        return None  # Return None for empty strings to save as NULL
    
    def validate_mandi_samiti_name(self, value):
        """Validate Mandi Samiti name uniqueness during creation."""
        if value and len(value.strip()) > 0:
            mandi_value = value.strip()
            
            if Supplier.objects.filter(mandi_samiti_name=mandi_value).exists():
                raise serializers.ValidationError("Supplier with this Mandi Samiti name already exists.")
            
            return mandi_value
        return None  # Return None for empty strings to save as NULL


class SupplierUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating suppliers with partial validation.
    """
    
    class Meta:
        model = Supplier
        fields = [
            'name',
            'license_no',
            'gst_no',
            'mandi_samiti_name',
            'address',
            'phone'
        ]
    
    def validate_name(self, value):
        """Validate supplier name uniqueness during update."""
        if not value or not value.strip():
            raise serializers.ValidationError("Supplier name cannot be empty.")
        
        name_value = value.strip()
        
        # Exclude current instance from uniqueness check
        if self.instance and self.instance.name == name_value:
            return name_value
            
        if Supplier.objects.filter(name__iexact=name_value).exists():
            raise serializers.ValidationError("Supplier with this name already exists.")
        
        return name_value
    
    def validate_license_no(self, value):
        """Validate license number uniqueness during update."""
        if not value or not value.strip():
            raise serializers.ValidationError("License number cannot be empty.")
        
        license_value = value.strip()
        
        # Exclude current instance from uniqueness check
        if self.instance and self.instance.license_no == license_value:
            return license_value
            
        if Supplier.objects.filter(license_no=license_value).exists():
            raise serializers.ValidationError("Supplier with this license number already exists.")
        
        return license_value
    
    def validate_gst_no(self, value):
        """Validate GST number format and uniqueness during update."""
        if value and len(value.strip()) > 0:
            gst_value = value.strip().upper()
            if len(gst_value) != 15:
                raise serializers.ValidationError("GST number must be exactly 15 characters.")
            
            # Exclude current instance from uniqueness check
            if self.instance and self.instance.gst_no == gst_value:
                return gst_value
                
            if Supplier.objects.filter(gst_no=gst_value).exists():
                raise serializers.ValidationError("Supplier with this GST number already exists.")
            
            return gst_value
        return None  # Return None for empty strings to save as NULL
    
    def validate_mandi_samiti_name(self, value):
        """Validate Mandi Samiti name uniqueness during update."""
        if value and len(value.strip()) > 0:
            mandi_value = value.strip()
            
            # Exclude current instance from uniqueness check
            if self.instance and self.instance.mandi_samiti_name == mandi_value:
                return mandi_value
                
            if Supplier.objects.filter(mandi_samiti_name=mandi_value).exists():
                raise serializers.ValidationError("Supplier with this Mandi Samiti name already exists.")
            
            return mandi_value
        return None  # Return None for empty strings to save as NULL


class SupplierNameByGSTSerializer(serializers.ModelSerializer):
    """
    Serializer for fetching supplier name by GST number.
    Returns minimal supplier information.
    """
    
    class Meta:
        model = Supplier
        fields = ['supplier_id', 'name', 'gst_no']