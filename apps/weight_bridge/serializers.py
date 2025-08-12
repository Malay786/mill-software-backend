from rest_framework import serializers
from .models import (
    WeightBridgeEntry,
    DeductionConfig,
    WeightBridgeDeduction
)
from apps.suppliers.serializers import SupplierSerializer


class WeightBridgeEntrySerializer(serializers.ModelSerializer):
    """Serializer for WeightBridgeEntry model."""
    
    supplier = SupplierSerializer(read_only=True)
    supplier_id = serializers.UUIDField(write_only=True)
    
    class Meta:
        model = WeightBridgeEntry
        fields = [
            'weight_entry_id',
            'vehicle_no',
            'gross_weight',
            'tare_weight',
            'net_weight',
            'supplier',
            'supplier_id',
            'entry_time',
            'total_amt',
            'bag_quantity',
            'rate',
            'truckout',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['weight_entry_id', 'net_weight', 'created_at', 'updated_at']


class DeductionConfigSerializer(serializers.ModelSerializer):
    """Serializer for DeductionConfig model."""
    
    class Meta:
        model = DeductionConfig
        fields = [
            'config_id',
            'bardana_type',
            'dalali_factor',
            'broker',
            'op_inop',
            'up_oup',
            'is_active',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['config_id', 'created_at', 'updated_at']


class WeightBridgeDeductionSerializer(serializers.ModelSerializer):
    """Full serializer for WeightBridgeDeduction model."""
    
    weight_entry = WeightBridgeEntrySerializer(read_only=True)
    weight_entry_id = serializers.UUIDField(write_only=True)
    
    class Meta:
        model = WeightBridgeDeduction
        fields = [
            'deduction_id',
            'weight_entry',
            'weight_entry_id',
            'protein_content',
            'moisture_content',
            'moisture_deduction_percentage',
            'moisture_deduction_amount',
            'hecto_litre_weight',
            'jute_bags_count',
            'plastic_bags_count',
            'total_bags',
            'bardana_deduction_amount',
            'broker',
            'op_inop',
            'up_oup',
            'dalali_amount',
            'labour_amount',
            'tds_amount',
            'cd1_percentage_amount',
            'total_deduction_amount',
            'final_amount',
            'moisture_remark',
            'bardana_remark',
            'created_at',
            'updated_at'
        ]
        read_only_fields = [
            'deduction_id', 'total_bags', 'total_deduction_amount', 
            'final_amount', 'created_at', 'updated_at'
        ]


class DeductionCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating deductions with calculated fields."""
    
    weight_entry_id = serializers.UUIDField(write_only=True)
    
    class Meta:
        model = WeightBridgeDeduction
        fields = [
            'weight_entry_id',
            'protein_content',
            'moisture_content',
            'moisture_deduction_percentage',
            'hecto_litre_weight',
            'jute_bags_count',
            'plastic_bags_count',
            'broker',
            'op_inop',
            'up_oup',
            'moisture_remark',
            'bardana_remark'
        ]
    
    def create(self, validated_data):
        """Create deduction and calculate all amounts."""
        deduction = WeightBridgeDeduction.objects.create(**validated_data)
        deduction.calculate_deductions()
        deduction.save()
        return deduction


class DeductionSummarySerializer(serializers.ModelSerializer):
    """Summary serializer for WeightBridgeDeduction model."""
    
    weight_entry = serializers.SerializerMethodField()
    
    class Meta:
        model = WeightBridgeDeduction
        fields = [
            'deduction_id',
            'weight_entry',
            'total_deduction_amount',
            'final_amount',
            'broker',
            'op_inop',
            'up_oup',
            'moisture_content',
            'protein_content',
            'total_bags',
            'created_at'
        ]
    
    def get_weight_entry(self, obj):
        """Get simplified weight entry information."""
        entry = obj.weight_entry
        return {
            'weight_entry_id': str(entry.weight_entry_id),
            'vehicle_no': entry.vehicle_no,
            'net_weight': float(entry.net_weight),
            'total_amt': float(entry.total_amt),
            'supplier_name': entry.supplier.name,
            'entry_time': entry.entry_time.isoformat()
        }


class TodayVehicleSerializer(serializers.Serializer):
    """Serializer for today's vehicles endpoint."""
    
    date = serializers.DateField()
    vehicle_count = serializers.IntegerField()
    vehicles = serializers.ListField(child=serializers.CharField())


class VehicleDetailsSerializer(serializers.Serializer):
    """Serializer for vehicle details endpoint."""
    
    vehicle_no = serializers.CharField()
    total_entries = serializers.IntegerField()
    entries = serializers.ListField()


class TodaySummarySerializer(serializers.Serializer):
    """Serializer for today's summary endpoint."""
    
    date = serializers.DateField()
    total_entries = serializers.IntegerField()
    entries = serializers.ListField()
