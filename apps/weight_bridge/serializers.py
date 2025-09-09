from rest_framework import serializers
from decimal import Decimal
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
            'bill_amount',
            'total_amt',
            'bag_quantity',
            'rate',
            'po_no',
            'bill_no',
            'truckout',
            'qa_status',
            'delivery_type',
            'order',
            'created_at',
            'updated_at'
        ]
        read_only_fields = [
            'weight_entry_id', 'net_weight', 'tare_weight', 'truckout', 
            'delivery_type', 'order', 'created_at', 'updated_at'
        ]


class DeductionConfigSerializer(serializers.ModelSerializer):
    """Serializer for DeductionConfig model."""
    
    class Meta:
        model = DeductionConfig
        fields = [
            'config_id',
            'labour_factor',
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
            'quality_deduction',
            'bardana_deduction',
            'bal_sauda',
            'bill_extra',
            'bank_commission',
            'total_deduction_amount',
            'created_at',
            'updated_at'
        ]
        read_only_fields = [
            'deduction_id', 'dalali_amount', 'labour_amount',
            'total_deduction_amount', 'bill_extra', 'created_at', 'updated_at'
        ]
    
    def validate_bal_sauda(self, value):
        """Validate that only admins can modify bal_sauda."""
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            if request.user.role != 'ADMIN':
                raise serializers.ValidationError("Only admins can modify bal_sauda")
        return value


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
    
    def validate(self, data):
        """Validate that only admins can create deductions with bal_sauda."""
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            if request.user.role != 'ADMIN':
                raise serializers.ValidationError("Only admins can create deductions with bal_sauda")
        return data
    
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
            'op_inop',
            'hecto_litre_weight',
            'dalali_amount',
            'labour_amount',
            'tds_amount',
            'cd1_percentage_amount',
            'quality_deduction',
            'bardana_deduction',
            'bal_sauda',
            'bill_extra',
            'bank_commission',
            'created_at'
        ]
    
    def get_weight_entry(self, obj):
        """Get simplified weight entry information."""
        entry = obj.weight_entry
        return {
            'weight_entry_id': str(entry.weight_entry_id),
            'vehicle_no': entry.vehicle_no,
            'net_weight': float(entry.net_weight),
            'bill_amount': float(entry.bill_amount),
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
            'id', 'deduction', 'stack_no', 'protein_percentage', 
            'remark', 'deduction_percentage', 'no_of_bags', 'deduction_amount', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class MoistureDeductionSerializer(serializers.ModelSerializer):
    """Serializer for MoistureDeduction model."""
    
    class Meta:
        model = MoistureDeduction
        fields = [
            'id', 'deduction', 'stack_no', 'moisture_percentage', 
            'remark', 'deduction_percentage', 'no_of_bags', 'deduction_amount', 'created_at', 'updated_at'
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
            'id', 'deduction', 'remark', 'deduction_percentage', 'no_of_bags', 'deduction_amount', 
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class TodaySummarySerializer(serializers.Serializer):
    """Serializer for today's summary endpoint."""
    
    date = serializers.DateField()
    total_entries = serializers.IntegerField()
    entries = serializers.ListField()


# Operator-specific serializers (exclude deduction amounts/percentages)
class OperatorProteinDeductionSerializer(serializers.ModelSerializer):
    """Serializer for ProteinDeduction model - operator view (excludes deduction_percentage)."""
    
    class Meta:
        model = ProteinDeduction
        fields = [
            'id', 'stack_no', 'protein_percentage', 
            'remark', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class OperatorMoistureDeductionSerializer(serializers.ModelSerializer):
    """Serializer for MoistureDeduction model - operator view (excludes deduction_percentage)."""
    
    class Meta:
        model = MoistureDeduction
        fields = [
            'id', 'stack_no', 'moisture_percentage', 
            'remark', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class OperatorBardanaDeductionSerializer(serializers.ModelSerializer):
    """Serializer for BardanaDeduction model - operator view (excludes deduction_amount)."""
    
    class Meta:
        model = BardanaDeduction
        fields = [
            'id', 'number_of_bags', 'bag_type', 'quality',
            'remark', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class OperatorExtraDeductionSerializer(serializers.ModelSerializer):
    """Serializer for ExtraDeduction model - operator view (excludes deduction_percentage)."""
    
    class Meta:
        model = ExtraDeduction
        fields = [
            'id', 'remark', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class OperatorDeductionSerializer(serializers.ModelSerializer):
    """Serializer for WeightBridgeDeduction - operator view (excludes all financial and operational fields)."""
    
    protein_deductions = OperatorProteinDeductionSerializer(many=True, read_only=True)
    moisture_deductions = OperatorMoistureDeductionSerializer(many=True, read_only=True)
    bardana_deductions = OperatorBardanaDeductionSerializer(many=True, read_only=True)
    extra_deductions = OperatorExtraDeductionSerializer(many=True, read_only=True)
    
    class Meta:
        model = WeightBridgeDeduction
        fields = [
            'deduction_id',
            'weight_entry',
            'op_inop',
            'hecto_litre_weight',
            'dalali_amount',
            'variation',
            'variation_deduction_amount',
            'labour_amount',
            'tds_amount',
            'cd1_percentage_amount',
            'quality_deduction',
            'bardana_deduction',
            'bal_sauda',
            'bill_extra',
            'bank_commission',
            'protein_deductions',
            'moisture_deductions',
            'bardana_deductions',
            'extra_deductions',
            'total_deduction_amount'
        ]
        read_only_fields = [
            'deduction_id', 'total_deduction_amount'
        ]


# Operator input serializers for setting deduction details
class OperatorProteinDeductionInputSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating ProteinDeduction - operator input."""
    
    class Meta:
        model = ProteinDeduction
        fields = [
            'stack_no', 'protein_percentage', 'remark'
        ]


class OperatorMoistureDeductionInputSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating MoistureDeduction - operator input."""
    
    class Meta:
        model = MoistureDeduction
        fields = [
            'stack_no', 'moisture_percentage', 'remark'
        ]


class OperatorBardanaDeductionInputSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating BardanaDeduction - operator input."""
    
    class Meta:
        model = BardanaDeduction
        fields = [
            'number_of_bags', 'bag_type', 'quality', 'remark'
        ]
    
    def validate(self, data):
        """Validate that plastic bags can only have quality 0 or 7."""
        bag_type = data.get('bag_type')
        quality = data.get('quality')
        
        if bag_type == 'plastic' and quality not in ['0', '7']:
            raise serializers.ValidationError({
                'quality': f"For plastic bags, quality must be either '0' or '7'. Current value: {quality}"
            })
        
        return data


class OperatorExtraDeductionInputSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating ExtraDeduction - operator input."""
    
    class Meta:
        model = ExtraDeduction
        fields = [
            'remark'
        ]


class OperatorDeductionInputSerializer(serializers.ModelSerializer):
    """Serializer for updating WeightBridgeDeduction - operator input."""
    
    protein_deductions = OperatorProteinDeductionInputSerializer(many=True, required=False)
    moisture_deductions = OperatorMoistureDeductionInputSerializer(many=True, required=False)
    bardana_deductions = OperatorBardanaDeductionInputSerializer(many=True, required=False)
    extra_deductions = OperatorExtraDeductionInputSerializer(many=True, required=False)
    
    class Meta:
        model = WeightBridgeDeduction
        fields = [
            'op_inop',
            'hecto_litre_weight',
            'protein_deductions',
            'moisture_deductions',
            'bardana_deductions',
            'extra_deductions'
        ]


class OperatorCreateDeductionSerializer(serializers.ModelSerializer):
    """Serializer for creating WeightBridgeDeduction by weight bridge entry ID - operator input."""
    
    weight_entry_id = serializers.UUIDField(
        help_text="Weight bridge entry ID to create deduction for"
    )
    protein_deductions = OperatorProteinDeductionInputSerializer(many=True, required=False)
    moisture_deductions = OperatorMoistureDeductionInputSerializer(many=True, required=False)
    bardana_deductions = OperatorBardanaDeductionInputSerializer(many=True, required=False)
    extra_deductions = OperatorExtraDeductionInputSerializer(many=True, required=False)
    
    class Meta:
        model = WeightBridgeDeduction
        fields = [
            'weight_entry_id',
            'protein_deductions',
            'moisture_deductions',
            'bardana_deductions',
            'extra_deductions'
        ]
    
    def validate_weight_entry_id(self, value):
        """Validate that the weight bridge entry exists and doesn't already have a deduction."""
        try:
            weight_entry = WeightBridgeEntry.objects.get(weight_entry_id=value)
            if hasattr(weight_entry, 'deduction'):
                raise serializers.ValidationError("This weight bridge entry already has a deduction.")
            return value
        except WeightBridgeEntry.DoesNotExist:
            raise serializers.ValidationError("Weight bridge entry not found.")


# Admin-specific serializers for updating deduction percentages
class AdminProteinDeductionUpdateSerializer(serializers.ModelSerializer):
    """Serializer for admin to update protein deduction percentages."""
    
    class Meta:
        model = ProteinDeduction
        fields = ['id', 'deduction_percentage']
        read_only_fields = ['id']


class AdminMoistureDeductionUpdateSerializer(serializers.ModelSerializer):
    """Serializer for admin to update moisture deduction percentages."""
    
    class Meta:
        model = MoistureDeduction
        fields = ['id', 'deduction_percentage']
        read_only_fields = ['id']


class AdminExtraDeductionUpdateSerializer(serializers.ModelSerializer):
    """Serializer for admin to update extra deduction percentages."""
    
    class Meta:
        model = ExtraDeduction
        fields = ['id', 'deduction_percentage']
        read_only_fields = ['id']


class AdminDeductionUpdateSerializer(serializers.ModelSerializer):
    """Serializer for admin to update deduction percentages and operational fields."""
    
    protein_deductions = AdminProteinDeductionUpdateSerializer(many=True, required=False)
    moisture_deductions = AdminMoistureDeductionUpdateSerializer(many=True, required=False)
    extra_deductions = AdminExtraDeductionUpdateSerializer(many=True, required=False)
    
    class Meta:
        model = WeightBridgeDeduction
        fields = [
            'deduction_id',
            'op_inop',
            'hecto_litre_weight',
            'variation',
            'variation_deduction_amount',
            'tds_amount',
            'cd1_percentage_amount',
            'bal_sauda',
            'protein_deductions',
            'moisture_deductions',
            'extra_deductions',
            'total_deduction_amount'
        ]
        read_only_fields = [
            'deduction_id', 'total_deduction_amount'
        ]
    
    def validate_bal_sauda(self, value):
        """Validate that only admins can modify bal_sauda."""
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            if request.user.role != 'ADMIN':
                raise serializers.ValidationError("Only admins can modify bal_sauda")
        return value


class AllDeductionsSerializer(serializers.ModelSerializer):
    """Comprehensive serializer for viewing all deduction data."""
    
    weight_entry = serializers.SerializerMethodField()
    protein_deductions = ProteinDeductionSerializer(many=True, read_only=True)
    moisture_deductions = MoistureDeductionSerializer(many=True, read_only=True)
    bardana_deductions = BardanaDeductionSerializer(many=True, read_only=True)
    extra_deductions = ExtraDeductionSerializer(many=True, read_only=True)
    
    class Meta:
        model = WeightBridgeDeduction
        fields = [
            'deduction_id',
            'weight_entry',
            'op_inop',
            'hecto_litre_weight',
            'dalali_amount',
            'variation',
            'variation_deduction_amount',
            'labour_amount',
            'tds_amount',
            'cd1_percentage_amount',
            'total_deduction_amount',
            'quality_deduction',
            'bardana_deduction',
            'bal_sauda',
            'bill_extra',
            'bank_commission',
            'protein_deductions',
            'moisture_deductions',
            'bardana_deductions',
            'extra_deductions',
            'created_at',
            'updated_at'
        ]
    
    def get_weight_entry(self, obj):
        """Get comprehensive weight entry information."""
        entry = obj.weight_entry
        return {
            'weight_entry_id': str(entry.weight_entry_id),
            'vehicle_no': entry.vehicle_no,
            'gross_weight': float(entry.gross_weight),
            'tare_weight': float(entry.tare_weight),
            'net_weight': float(entry.net_weight),
            'bill_weight': float(entry.bill_weight),
            'bill_amount': float(entry.bill_amount),
            'total_amt': float(entry.total_amt),
            'bag_quantity': entry.bag_quantity,
            'rate': float(entry.rate),
            'po_no': entry.po_no,
            'bill_no': entry.bill_no,
            'supplier': {
                'supplier_id': str(entry.supplier.supplier_id),
                'name': entry.supplier.name,
                'license_no': entry.supplier.license_no,
                'gst_no': entry.supplier.gst_no
            },
            'entry_time': entry.entry_time.isoformat(),
            'truckout': entry.truckout,
            'created_at': entry.created_at.isoformat()
        }


class WeightBridgeEntryWithDeductionSerializer(serializers.ModelSerializer):
    """Serializer for weight bridge entry with deduction details."""
    
    supplier = SupplierSerializer(read_only=True)
    deduction = serializers.SerializerMethodField()
    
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
            'entry_time',
            'bill_amount',
            'total_amt',
            'bag_quantity',
            'rate',
            'po_no',
            'bill_no',
            'truckout',
            'qa_status',
            'created_at',
            'updated_at',
            'deduction'
        ]
    
    def get_deduction(self, obj):
        """Get deduction information if available."""
        try:
            deduction = obj.deduction
            return {
                'deduction_id': str(deduction.deduction_id),
                'op_inop': deduction.op_inop,
                'hecto_litre_weight': float(deduction.hecto_litre_weight) if deduction.hecto_litre_weight else None,
                'dalali_amount': float(deduction.dalali_amount),
                'variation': float(deduction.variation),
                'variation_deduction_amount': float(deduction.variation_deduction_amount),
                'labour_amount': float(deduction.labour_amount),
                'tds_amount': float(deduction.tds_amount),
                'cd1_percentage_amount': float(deduction.cd1_percentage_amount),
                'quality_deduction': float(deduction.quality_deduction),
                'bardana_deduction': float(deduction.bardana_deduction),
                'bill_extra': float(deduction.bill_extra),
                'bal_sauda': float(deduction.bal_sauda) if deduction.bal_sauda else 0.0,
                'bank_commission': float(deduction.bank_commission),
                'total_deduction_amount': float(deduction.total_deduction_amount),
                'protein_deductions': ProteinDeductionSerializer(deduction.protein_deductions.all(), many=True).data,
                'moisture_deductions': MoistureDeductionSerializer(deduction.moisture_deductions.all(), many=True).data,
                'bardana_deductions': BardanaDeductionSerializer(deduction.bardana_deductions.all(), many=True).data,
                'extra_deductions': ExtraDeductionSerializer(deduction.extra_deductions.all(), many=True).data,
                'created_at': deduction.created_at.isoformat(),
                'updated_at': deduction.updated_at.isoformat()
            }
        except WeightBridgeDeduction.DoesNotExist:
            return None


class POComparisonSerializer(serializers.Serializer):
    """Serializer for PO comparison data."""
    
    po_no = serializers.CharField()
    po_total_quantity = serializers.DecimalField(max_digits=10, decimal_places=2)
    po_rate = serializers.DecimalField(max_digits=10, decimal_places=2)
    status = serializers.CharField()
    supplier_name = serializers.CharField()
    po_date = serializers.DateField()
    total_delivered_weight = serializers.DecimalField(max_digits=10, decimal_places=2)
    total_delivered_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    weight_entries_count = serializers.IntegerField()
    weight_entries = WeightBridgeEntryWithDeductionSerializer(many=True)


class POComparisonSummarySerializer(serializers.Serializer):
    """Serializer for PO comparison summary data."""
    
    po_no = serializers.CharField()
    po_total_quantity = serializers.DecimalField(max_digits=10, decimal_places=2)
    po_rate = serializers.DecimalField(max_digits=10, decimal_places=2)
    status = serializers.CharField()
    supplier_name = serializers.CharField()
    po_date = serializers.DateField()
    total_delivered_weight = serializers.DecimalField(max_digits=10, decimal_places=2)
    total_delivered_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    weight_entries_count = serializers.IntegerField()
    completion_percentage = serializers.DecimalField(max_digits=5, decimal_places=2)


class AdminProteinDeductionSerializer(serializers.ModelSerializer):
    """Admin serializer for ProteinDeduction model - allows updating no_of_bags."""
    
    class Meta:
        model = ProteinDeduction
        fields = [
            'id', 'deduction', 'stack_no', 'protein_percentage', 
            'remark', 'deduction_percentage', 'no_of_bags', 'deduction_amount', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class AdminMoistureDeductionSerializer(serializers.ModelSerializer):
    """Admin serializer for MoistureDeduction model - allows updating no_of_bags."""
    
    class Meta:
        model = MoistureDeduction
        fields = [
            'id', 'deduction', 'stack_no', 'moisture_percentage', 
            'remark', 'deduction_percentage', 'no_of_bags', 'deduction_amount', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class AdminExtraDeductionSerializer(serializers.ModelSerializer):
    """Admin serializer for ExtraDeduction model - allows updating no_of_bags."""
    
    class Meta:
        model = ExtraDeduction
        fields = [
            'id', 'deduction', 'remark', 'deduction_percentage', 'no_of_bags', 'deduction_amount', 
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


# Admin-specific input serializers for creating deductions
class AdminProteinDeductionInputSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating ProteinDeduction - admin input with deduction_percentage and no_of_bags."""
    
    class Meta:
        model = ProteinDeduction
        fields = [
            'stack_no', 'protein_percentage', 'remark', 'deduction_percentage', 'no_of_bags'
        ]


class AdminMoistureDeductionInputSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating MoistureDeduction - admin input with deduction_percentage and no_of_bags."""
    
    class Meta:
        model = MoistureDeduction
        fields = [
            'stack_no', 'moisture_percentage', 'remark', 'deduction_percentage', 'no_of_bags'
        ]


class AdminBardanaDeductionInputSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating BardanaDeduction - admin input (same as operator since no percentage field)."""
    
    class Meta:
        model = BardanaDeduction
        fields = [
            'number_of_bags', 'bag_type', 'quality', 'remark'
        ]
    
    def validate(self, data):
        """Validate that plastic bags can only have quality 0 or 7."""
        bag_type = data.get('bag_type')
        quality = data.get('quality')
        
        if bag_type == 'plastic' and quality not in ['0', '7']:
            raise serializers.ValidationError({
                'quality': f"For plastic bags, quality must be either '0' or '7'. Current value: {quality}"
            })
        
        return data


class AdminExtraDeductionInputSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating ExtraDeduction - admin input with deduction_percentage and no_of_bags."""
    
    class Meta:
        model = ExtraDeduction
        fields = [
            'remark', 'deduction_percentage', 'no_of_bags'
        ]


class AdminCreateDeductionSerializer(serializers.ModelSerializer):
    """Serializer for creating WeightBridgeDeduction by weight bridge entry ID - admin input with percentages."""
    
    weight_entry_id = serializers.UUIDField(
        help_text="Weight bridge entry ID to create deduction for"
    )
    protein_deductions = AdminProteinDeductionInputSerializer(many=True, required=False)
    moisture_deductions = AdminMoistureDeductionInputSerializer(many=True, required=False)
    bardana_deductions = AdminBardanaDeductionInputSerializer(many=True, required=False)
    extra_deductions = AdminExtraDeductionInputSerializer(many=True, required=False)
    
    class Meta:
        model = WeightBridgeDeduction
        fields = [
            'weight_entry_id',
            'protein_deductions',
            'moisture_deductions',
            'bardana_deductions',
            'extra_deductions'
        ]
    
    def validate_weight_entry_id(self, value):
        """Validate that the weight bridge entry exists and doesn't already have a deduction."""
        try:
            weight_entry = WeightBridgeEntry.objects.get(weight_entry_id=value)
            if hasattr(weight_entry, 'deduction'):
                raise serializers.ValidationError("This weight bridge entry already has a deduction.")
            return value
        except WeightBridgeEntry.DoesNotExist:
            raise serializers.ValidationError("Weight bridge entry not found.")
