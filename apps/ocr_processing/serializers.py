from rest_framework import serializers
from .models import (
    DocumentScan, BillScan, NineHourScan, GatePassScan, 
    AnuyogPatraScan, DocumentComparison, DocumentType
)


class DocumentScanSerializer(serializers.ModelSerializer):
    """Base serializer for document scans"""
    
    class Meta:
        model = DocumentScan
        fields = [
            'scan_id', 'document_type', 'uploaded_by', 'original_image',
            'processed_image', 'status', 'extracted_data', 'confidence_score',
            'is_validated', 'validation_errors', 'validated_by', 'validated_at',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'scan_id', 'uploaded_by', 'processed_image', 'status',
            'extracted_data', 'confidence_score', 'is_validated',
            'validation_errors', 'validated_by', 'validated_at',
            'created_at', 'updated_at'
        ]


class BillScanSerializer(serializers.ModelSerializer):
    """Serializer for Bill scan results"""
    document_scan = DocumentScanSerializer(read_only=True)
    
    class Meta:
        model = BillScan
        fields = [
            'document_scan', 'supplier_name', 'receiver_name', 'quantity',
            'bag_count', 'hsn_code', 'rate', 'value_of_supply', 'product_name',
            'vehicle_number', 'sender_gst_number', 'receiver_gst_number',
            'state', 'scanned_weight'
        ]


class NineHourScanSerializer(serializers.ModelSerializer):
    """Serializer for 9-Hour scan results"""
    document_scan = DocumentScanSerializer(read_only=True)
    
    class Meta:
        model = NineHourScan
        fields = [
            'document_scan', 'supplier_name', 'receiver_name', 'rate',
            'total_amount', 'sender_mandi_license', 'receiver_mandi_license',
            'weight'
        ]


class GatePassScanSerializer(serializers.ModelSerializer):
    """Serializer for Gate Pass scan results"""
    document_scan = DocumentScanSerializer(read_only=True)
    
    class Meta:
        model = GatePassScan
        fields = [
            'document_scan', 'supplier_name', 'receiver_name', 'rate',
            'total_amount', 'product_name', 'vehicle_number', 'weight',
            'bag_count'
        ]


class AnuyogPatraScanSerializer(serializers.ModelSerializer):
    """Serializer for Anuyog Patra scan results"""
    document_scan = DocumentScanSerializer(read_only=True)
    
    class Meta:
        model = AnuyogPatraScan
        fields = [
            'document_scan', 'supplier_name', 'receiver_name',
            'reference_number', 'date_issued', 'additional_data'
        ]


class DocumentUploadSerializer(serializers.Serializer):
    """Serializer for document upload"""
    document_type = serializers.ChoiceField(choices=DocumentType.choices)
    image = serializers.ImageField()
    
    def validate_image(self, value):
        """Validate uploaded image"""
        # Check file size (max 10MB)
        if value.size > 10 * 1024 * 1024:
            raise serializers.ValidationError("Image file too large. Maximum size is 10MB.")
        
        # Check file format
        allowed_formats = ['JPEG', 'JPG', 'PNG', 'TIFF', 'BMP']
        if hasattr(value, 'image'):
            if value.image.format not in allowed_formats:
                raise serializers.ValidationError(f"Unsupported image format. Allowed formats: {', '.join(allowed_formats)}")
        
        return value


class DocumentValidationSerializer(serializers.Serializer):
    """Serializer for document validation"""
    scan_id = serializers.UUIDField()
    validation_data = serializers.JSONField()
    is_approved = serializers.BooleanField()
    comments = serializers.CharField(max_length=500, required=False, allow_blank=True)


class DocumentComparisonSerializer(serializers.ModelSerializer):
    """Serializer for document comparison results"""
    bill_scan = BillScanSerializer(read_only=True)
    nine_hour_scan = NineHourScanSerializer(read_only=True)
    gate_pass_scan = GatePassScanSerializer(read_only=True)
    anuyog_patra_scan = AnuyogPatraScanSerializer(read_only=True)
    
    class Meta:
        model = DocumentComparison
        fields = [
            'comparison_id', 'bill_scan', 'nine_hour_scan', 'gate_pass_scan',
            'anuyog_patra_scan', 'comparison_type', 'matching_fields',
            'mismatching_fields', 'overall_match_percentage', 'can_proceed',
            'approved_by', 'approved_at', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'comparison_id', 'matching_fields', 'mismatching_fields',
            'overall_match_percentage', 'can_proceed', 'created_at', 'updated_at'
        ]


class ComparisonRequestSerializer(serializers.Serializer):
    """Serializer for comparison request"""
    document_type_1 = serializers.ChoiceField(choices=DocumentType.choices)
    scan_id_1 = serializers.UUIDField()
    document_type_2 = serializers.ChoiceField(choices=DocumentType.choices)
    scan_id_2 = serializers.UUIDField()
    
    def validate(self, data):
        """Validate comparison request"""
        if data['document_type_1'] == data['document_type_2']:
            raise serializers.ValidationError("Cannot compare documents of the same type")
        
        if data['scan_id_1'] == data['scan_id_2']:
            raise serializers.ValidationError("Cannot compare a document with itself")
        
        return data


class QuickScanResponseSerializer(serializers.Serializer):
    """Serializer for quick scan response"""
    scan_id = serializers.UUIDField()
    document_type = serializers.CharField()
    status = serializers.CharField()
    confidence_score = serializers.FloatField()
    extracted_data = serializers.JSONField()
    processing_time = serializers.FloatField()
    validation_required = serializers.BooleanField()
    
    
class ProcessingStatusSerializer(serializers.Serializer):
    """Serializer for processing status"""
    scan_id = serializers.UUIDField()
    status = serializers.CharField()
    progress_percentage = serializers.IntegerField()
    estimated_completion = serializers.DateTimeField(allow_null=True)
    error_message = serializers.CharField(allow_null=True)