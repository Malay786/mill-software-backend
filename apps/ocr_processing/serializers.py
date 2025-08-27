from rest_framework import serializers
from decimal import Decimal
from .models import OCRSession, OCRProcessingLog, DocumentType, ProcessingStatus
from .database_service import OCRDatabaseService, OCRDataStatus


class OCRSessionSerializer(serializers.ModelSerializer):
    """Serializer for OCR session tracking"""
    
    class Meta:
        model = OCRSession
        fields = [
            'session_id', 'vehicle_number', 'uploaded_by', 'status',
            'documents_uploaded', 'documents_processed', 'is_validated',
            'validated_by', 'validated_at', 'weight_bridge_entry_created',
            'weight_bridge_entry_id', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'session_id', 'uploaded_by', 'status', 'documents_uploaded',
            'documents_processed', 'is_validated', 'validated_by',
            'validated_at', 'weight_bridge_entry_created',
            'weight_bridge_entry_id', 'created_at', 'updated_at'
        ]


class OCRProcessingLogSerializer(serializers.ModelSerializer):
    """Serializer for OCR processing logs"""
    
    class Meta:
        model = OCRProcessingLog
        fields = [
            'log_id', 'session_id', 'activity_type', 'document_type',
            'status', 'success', 'error_message', 'processing_time_ms',
            'confidence_score', 'created_at'
        ]
        read_only_fields = [
            'log_id', 'session_id', 'activity_type', 'document_type',
            'status', 'success', 'error_message', 'processing_time_ms',
            'confidence_score', 'created_at'
        ]


class DocumentUploadSerializer(serializers.Serializer):
    """Serializer for document upload"""
    session_id = serializers.UUIDField(required=False)
    vehicle_number = serializers.CharField(max_length=20, required=False)
    document_type = serializers.ChoiceField(choices=DocumentType.choices, required=False)  # Made optional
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


class OCRSessionDataSerializer(serializers.Serializer):
    """Serializer for OCR session data from Redis"""
    session_id = serializers.UUIDField()
    vehicle_number = serializers.CharField()
    status = serializers.CharField()
    documents_data = serializers.DictField()
    validation_results = serializers.DictField(required=False, allow_null=True)
    weight_bridge_ready = serializers.BooleanField()
    created_at = serializers.CharField()
    updated_at = serializers.CharField(required=False, allow_null=True)


class DocumentDataSerializer(serializers.Serializer):
    """Serializer for document data from Redis"""
    document_type = serializers.CharField()
    extracted_data = serializers.DictField()
    image_path = serializers.CharField(required=False, allow_null=True)
    confidence_score = serializers.FloatField(required=False, allow_null=True)
    processed_at = serializers.CharField()
    status = serializers.CharField()


class ValidationRequestSerializer(serializers.Serializer):
    """Serializer for validation request"""
    session_id = serializers.UUIDField()
    validated_by = serializers.UUIDField()


class WeightBridgeEntryRequestSerializer(serializers.Serializer):
    """Serializer for weight bridge entry creation"""
    session_id = serializers.UUIDField()
    gross_weight = serializers.DecimalField(max_digits=10, decimal_places=2)
    tare_weight = serializers.DecimalField(max_digits=10, decimal_places=2, required=False, default=Decimal('0.00'))
    supplier_id = serializers.CharField(required=False, allow_blank=True)


class ValidationResultsSerializer(serializers.Serializer):
    """Serializer for validation results"""
    validated_by = serializers.UUIDField()
    validated_at = serializers.CharField()
    validation_status = serializers.CharField()
    extracted_data = serializers.DictField()
    weight_bridge_data = serializers.DictField()
    validation_errors = serializers.ListField(child=serializers.CharField())
    warnings = serializers.ListField(child=serializers.CharField(), required=False)


class WeightBridgeDataSerializer(serializers.Serializer):
    """Serializer for weight bridge data"""
    vehicle_no = serializers.CharField()
    supplier_name = serializers.CharField()
    product_name = serializers.CharField()
    rate = serializers.DecimalField(max_digits=10, decimal_places=2)
    bag_quantity = serializers.IntegerField()
    total_amt = serializers.DecimalField(max_digits=12, decimal_places=2)
    session_id = serializers.UUIDField()
    is_up_vehicle = serializers.BooleanField()
    documents_processed = serializers.ListField(child=serializers.CharField())


class ProcessingStatusSerializer(serializers.Serializer):
    """Serializer for processing status"""
    session_id = serializers.UUIDField()
    status = serializers.CharField()
    vehicle_number = serializers.CharField()
    documents_count = serializers.IntegerField()
    validation_results = serializers.DictField(required=False, allow_null=True)
    weight_bridge_ready = serializers.BooleanField()


class QuickScanResponseSerializer(serializers.Serializer):
    """Serializer for quick scan response"""
    session_id = serializers.UUIDField()
    document_type = serializers.CharField()
    status = serializers.CharField()
    confidence_score = serializers.FloatField()
    extracted_data = serializers.DictField()
    processing_time = serializers.FloatField()
    validation_required = serializers.BooleanField()


class SessionSummarySerializer(serializers.Serializer):
    """Serializer for session summary"""
    session_id = serializers.UUIDField()
    vehicle_number = serializers.CharField()
    status = serializers.CharField()
    documents_uploaded = serializers.ListField(child=serializers.CharField())
    documents_processed = serializers.ListField(child=serializers.CharField())
    is_validated = serializers.BooleanField()
    weight_bridge_ready = serializers.BooleanField()
    created_at = serializers.CharField()
    updated_at = serializers.CharField(required=False, allow_null=True)