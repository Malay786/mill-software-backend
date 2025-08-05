from rest_framework import serializers
from .models import Product


class ProductSerializer(serializers.ModelSerializer):
    """
    Serializer for Product model with full CRUD operations.
    """
    
    class Meta:
        model = Product
        fields = [
            'product_id',
            'name',
            'hsn_code',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['product_id', 'created_at', 'updated_at']
    
    def validate_name(self, value):
        """Validate product name is not empty and properly formatted."""
        if not value or not value.strip():
            raise serializers.ValidationError("Product name cannot be empty.")
        return value.strip()
    
    def validate_hsn_code(self, value):
        """Validate HSN code format."""
        if not value or not value.strip():
            raise serializers.ValidationError("HSN code is required.")
        
        hsn_value = value.strip()
        # Basic HSN code validation (typically 4-8 digits)
        if not hsn_value.isdigit() or len(hsn_value) < 4 or len(hsn_value) > 8:
            raise serializers.ValidationError("HSN code must be 4-8 digits.")
        
        return hsn_value


class ProductDropdownSerializer(serializers.ModelSerializer):
    """
    Minimal serializer for dropdown/select options.
    """
    
    class Meta:
        model = Product
        fields = ['product_id', 'name', 'hsn_code']


class ProductCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating new products with validation.
    """
    
    class Meta:
        model = Product
        fields = ['name', 'hsn_code']
    
    def validate_name(self, value):
        """Validate product name uniqueness."""
        if not value or not value.strip():
            raise serializers.ValidationError("Product name is required.")
        
        name_value = value.strip()
        if Product.objects.filter(name__iexact=name_value).exists():
            raise serializers.ValidationError("Product with this name already exists.")
        
        return name_value
    
    def validate_hsn_code(self, value):
        """Validate HSN code format."""
        if not value or not value.strip():
            raise serializers.ValidationError("HSN code is required.")
        
        hsn_value = value.strip()
        if not hsn_value.isdigit() or len(hsn_value) < 4 or len(hsn_value) > 8:
            raise serializers.ValidationError("HSN code must be 4-8 digits.")
        
        return hsn_value


class ProductUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating products with partial validation.
    """
    
    class Meta:
        model = Product
        fields = ['name', 'hsn_code']
    
    def validate_name(self, value):
        """Validate product name uniqueness during update."""
        if not value or not value.strip():
            raise serializers.ValidationError("Product name cannot be empty.")
        
        name_value = value.strip()
        
        # Exclude current instance from uniqueness check
        if self.instance and self.instance.name == name_value:
            return name_value
            
        if Product.objects.filter(name__iexact=name_value).exists():
            raise serializers.ValidationError("Product with this name already exists.")
        
        return name_value
    
    def validate_hsn_code(self, value):
        """Validate HSN code format during update."""
        if not value or not value.strip():
            raise serializers.ValidationError("HSN code cannot be empty.")
        
        hsn_value = value.strip()
        if not hsn_value.isdigit() or len(hsn_value) < 4 or len(hsn_value) > 8:
            raise serializers.ValidationError("HSN code must be 4-8 digits.")
        
        return hsn_value


class HSNCodeSerializer(serializers.Serializer):
    """
    Serializer for HSN code dropdown data.
    """
    hsn_code = serializers.CharField()
    count = serializers.IntegerField(help_text="Number of products with this HSN code")