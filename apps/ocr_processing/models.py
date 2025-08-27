import uuid
from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


class DocumentType(models.TextChoices):
    BILL = 'BILL', 'Bill'
    NINE_HOUR = 'NINE_HOUR', '9-Hour Form'
    GATE_PASS = 'GATE_PASS', 'Gate Pass'
    ANUYOG_PATRA = 'ANUYOG_PATRA', 'Anuyog Patra'


class ProcessingStatus(models.TextChoices):
    UPLOADED = 'UPLOADED', 'Uploaded'
    PROCESSING = 'PROCESSING', 'Processing'
    COMPLETED = 'COMPLETED', 'Completed'
    FAILED = 'FAILED', 'Failed'
    VALIDATED = 'VALIDATED', 'Validated'
    READY_FOR_WEIGHT_BRIDGE = 'READY_FOR_WEIGHT_BRIDGE', 'Ready for Weight Bridge'


class OCRSession(models.Model):
    """
    Model to track OCR sessions with all session data stored in database.
    """
    session_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    vehicle_number = models.CharField(max_length=20, db_index=True, null=True, blank=True)  # Allow NULL initially
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ocr_sessions')
    
    # Session status
    status = models.CharField(max_length=30, choices=ProcessingStatus.choices, default=ProcessingStatus.UPLOADED)
    
    # Vehicle type determination
    is_up_vehicle = models.BooleanField(null=True, blank=True)
    required_documents = models.JSONField(default=list, blank=True)
    
    # Document tracking
    documents_uploaded = models.JSONField(default=list, blank=True)
    documents_processed = models.JSONField(default=list, blank=True)
    
    # Session data storage (replaces Redis)
    session_data = models.JSONField(default=dict, blank=True)
    documents_data = models.JSONField(default=dict, blank=True)
    validation_results = models.JSONField(null=True, blank=True)
    weight_bridge_data = models.JSONField(null=True, blank=True)
    
    # Validation
    is_validated = models.BooleanField(default=False)
    validated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='validated_sessions')
    validated_at = models.DateTimeField(null=True, blank=True)
    
    # Weight bridge integration
    weight_bridge_ready = models.BooleanField(default=False)
    weight_bridge_entry_created = models.BooleanField(default=False)
    weight_bridge_entry_id = models.UUIDField(null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'ocr_sessions'
        ordering = ['-created_at']
        verbose_name = 'OCR Session'
        verbose_name_plural = 'OCR Sessions'

    def __str__(self):
        return f"OCR Session {self.session_id} - {self.vehicle_number or 'No Vehicle'}"


class OCRProcessingLog(models.Model):
    """
    Model to log OCR processing activities for audit and debugging purposes.
    """
    log_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session_id = models.UUIDField(db_index=True)
    
    # Log details
    activity_type = models.CharField(max_length=50)  # e.g., 'document_upload', 'ocr_processing', 'validation', 'weight_bridge_entry'
    document_type = models.CharField(max_length=20, choices=DocumentType.choices, null=True, blank=True)
    
    # Status and results
    status = models.CharField(max_length=30, choices=ProcessingStatus.choices)
    success = models.BooleanField(default=True)
    error_message = models.TextField(blank=True)
    
    # Processing details
    processing_time_ms = models.IntegerField(null=True, blank=True)
    confidence_score = models.FloatField(null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'ocr_processing_logs'
        ordering = ['-created_at']
        verbose_name = 'OCR Processing Log'
        verbose_name_plural = 'OCR Processing Logs'

    def __str__(self):
        return f"OCR Log {self.log_id} - {self.activity_type} - {self.status}"