from rest_framework import serializers
from .models import (
    WeightBridgeEntry,
    MoistureDeductionConfig,
    BardanaDeductionConfig,
    WeightBridgeDeduction
)


class MoistureDeductionConfigSerializer(serializers.ModelSerializer):
    """Serializer for moisture deduction configuration."""
    
    class Meta:
        model = MoistureDeductionConfig
        fields = [
            'config_id', 'min_moisture', 'max_moisture', 'deduction_percentage',
            'description', 'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['config_id', 'created_at', 'updated_at']


class BardanaDeductionConfigSerializer(serializers.ModelSerializer):
    """Serializer for bardana deduction configuration."""
    
    bardana_type_display = serializers.CharField(
        source='get_bardana_type_display',
        read_only=True
    )
    
    class Meta:
        model = BardanaDeductionConfig
        fields = [
            'config_id', 'bardana_type', 'bardana_type_display', 'deduction_per_bag',
            'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['config_id', 'created_at', 'updated_at']


class WeightBridgeEntrySerializer(serializers.ModelSerializer):
    """Serializer for weight bridge entry."""
    
    supplier_name = serializers.CharField(source='supplier.name', read_only=True)
    
    class Meta:
        model = WeightBridgeEntry
        fields = [
            'weight_entry_id', 'vehicle_no', 'gross_weight', 'tare_weight', 'net_weight',
            'supplier', 'supplier_name', 'entry_time', 'total_amt', 'bag_quantity',
            'rate', 'created_at', 'updated_at'
        ]
        read_only_fields = ['weight_entry_id', 'net_weight', 'created_at', 'updated_at']


class WeightBridgeDeductionSerializer(serializers.ModelSerializer):
    """Serializer for weight bridge deduction."""
    
    weight_entry = WeightBridgeEntrySerializer(read_only=True)
    weight_entry_id = serializers.UUIDField(write_only=True)
    
    class Meta:
        model = WeightBridgeDeduction
        fields = [
            'deduction_id', 'weight_entry', 'weight_entry_id',
            'protein_content', 'moisture_content', 'moisture_deduction_percentage',
            'moisture_deduction_amount', 'hecto_litre_weight',
            'jute_bags_count', 'plastic_bags_count', 'jute_deduction_amount',
            'plastic_deduction_amount', 'total_bags', 'total_deduction_amount',
            'final_amount', 'moisture_remark', 'bardana_remark',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'deduction_id', 'moisture_deduction_percentage', 'moisture_deduction_amount',
            'jute_deduction_amount', 'plastic_deduction_amount', 'total_bags',
            'total_deduction_amount', 'final_amount', 'created_at', 'updated_at'
        ]
    
    def create(self, validated_data):
        weight_entry_id = validated_data.pop('weight_entry_id')
        try:
            weight_entry = WeightBridgeEntry.objects.get(weight_entry_id=weight_entry_id)
        except WeightBridgeEntry.DoesNotExist:
            raise serializers.ValidationError("Weight bridge entry not found")
        
        deduction = WeightBridgeDeduction.objects.create(
            weight_entry=weight_entry,
            **validated_data
        )
        
        # Calculate deductions
        deduction.calculate_deductions()
        deduction.save()
        
        return deduction
    
    def update(self, instance, validated_data):
        # Remove weight_entry_id if present
        validated_data.pop('weight_entry_id', None)
        
        # Update instance
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        # Recalculate deductions
        instance.calculate_deductions()
        instance.save()
        
        return instance


class DeductionCreateSerializer(serializers.ModelSerializer):
    """Simplified serializer for creating deductions."""
    
    weight_entry_id = serializers.UUIDField()
    
    class Meta:
        model = WeightBridgeDeduction
        fields = [
            'weight_entry_id', 'protein_content', 'moisture_content',
            'hecto_litre_weight', 'jute_bags_count', 'plastic_bags_count',
            'moisture_remark', 'bardana_remark'
        ]
    
    def create(self, validated_data):
        weight_entry_id = validated_data.pop('weight_entry_id')
        try:
            weight_entry = WeightBridgeEntry.objects.get(weight_entry_id=weight_entry_id)
        except WeightBridgeEntry.DoesNotExist:
            raise serializers.ValidationError("Weight bridge entry not found")
        
        # Check if deduction already exists
        if WeightBridgeDeduction.objects.filter(weight_entry=weight_entry).exists():
            raise serializers.ValidationError("Deduction already exists for this weight entry")
        
        deduction = WeightBridgeDeduction.objects.create(
            weight_entry=weight_entry,
            **validated_data
        )
        
        # Calculate deductions
        deduction.calculate_deductions()
        deduction.save()
        
        return deduction


class DeductionSummarySerializer(serializers.ModelSerializer):
    """Serializer for deduction summary with weight entry details."""
    
    vehicle_no = serializers.CharField(source='weight_entry.vehicle_no', read_only=True)
    supplier_name = serializers.CharField(source='weight_entry.supplier.name', read_only=True)
    net_weight = serializers.DecimalField(source='weight_entry.net_weight', read_only=True, max_digits=10, decimal_places=2)
    original_amount = serializers.DecimalField(source='weight_entry.total_amt', read_only=True, max_digits=10, decimal_places=2)
    entry_time = serializers.DateTimeField(source='weight_entry.entry_time', read_only=True)
    
    class Meta:
        model = WeightBridgeDeduction
        fields = [
            'deduction_id', 'vehicle_no', 'supplier_name', 'net_weight', 'original_amount',
            'protein_content', 'moisture_content', 'moisture_deduction_percentage',
            'moisture_deduction_amount', 'hecto_litre_weight',
            'jute_bags_count', 'plastic_bags_count', 'jute_deduction_amount',
            'plastic_deduction_amount', 'total_bags', 'total_deduction_amount',
            'final_amount', 'moisture_remark', 'bardana_remark', 'entry_time'
        ] 