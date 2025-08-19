from rest_framework import serializers
from .models import (
    WeightBridgeEntry,
    DeductionConfig,
    WeightBridgeDeduction,
    ProteinDeduction,
    MoistureDeduction,
    BardanaDeduction,
    ExtraDeduction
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
            'bill_weight',
            'supplier',
            'supplier_id',
            'entry_time',
            'total_amt',
            'bag_quantity',
            'rate',
            'po_no',
            'bill_no',
            'bill_amount',
            'truckout',
            'created_at',
            'updated_at'
        ]
        read_only_fields = [
            'weight_entry_id', 'net_weight', 'tare_weight', 'truckout', 
            'created_at', 'updated_at'
        ]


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
            'op_inop',
            'hecto_litre_weight',
            'dalali_amount',
            'variation',
            'variation_deduction_amount',
            'labour_amount',
            'tds_amount',
            'cd1_percentage_amount',
            'total_deduction_amount',
            'final_amount',
            'created_at',
            'updated_at'
        ]
        read_only_fields = [
            'deduction_id', 'dalali_amount', 'labour_amount',
            'total_deduction_amount', 'final_amount', 'created_at', 'updated_at'
        ]


class DeductionCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating deductions with calculated fields."""
    
    weight_entry_id = serializers.UUIDField(write_only=True)
    
    class Meta:
        model = WeightBridgeDeduction
        fields = [
            'weight_entry_id',
            'op_inop',
            'hecto_litre_weight',
            'variation',
            'variation_deduction_amount',
            'tds_amount',
            'cd1_percentage_amount'
        ]
    
    def create(self, validated_data):
        """Create deduction and calculate all amounts."""
        deduction = WeightBridgeDeduction.objects.create(**validated_data)
        deduction.calculate_total_deduction()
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
            'op_inop',
            'hecto_litre_weight',
            'dalali_amount',
            'labour_amount',
            'tds_amount',
            'cd1_percentage_amount',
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


class ProteinDeductionSerializer(serializers.ModelSerializer):
    """Serializer for ProteinDeduction model."""
    
    class Meta:
        model = ProteinDeduction
        fields = [
            'id', 'deduction', 'stack_name', 'protein_percentage', 
            'remark', 'deduction_amount', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class MoistureDeductionSerializer(serializers.ModelSerializer):
    """Serializer for MoistureDeduction model."""
    
    class Meta:
        model = MoistureDeduction
        fields = [
            'id', 'deduction', 'stack_name', 'moisture_percentage', 
            'remark', 'deduction_amount', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class BardanaDeductionSerializer(serializers.ModelSerializer):
    """Serializer for BardanaDeduction model."""
    
    class Meta:
        model = BardanaDeduction
        fields = [
            'id', 'deduction', 'number_of_bags', 'bag_type', 'quality',
            'remark', 'deduction_amount', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class ExtraDeductionSerializer(serializers.ModelSerializer):
    """Serializer for ExtraDeduction model."""
    
    class Meta:
        model = ExtraDeduction
        fields = [
            'id', 'deduction', 'remark', 'deduction_amount', 
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class TodaySummarySerializer(serializers.Serializer):
    """Serializer for today's summary endpoint."""
    
    date = serializers.DateField()
    total_entries = serializers.IntegerField()
    entries = serializers.ListField()
