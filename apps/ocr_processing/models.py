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


class DocumentScan(models.Model):
    """Base model for all document scans"""
    scan_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    document_type = models.CharField(max_length=20, choices=DocumentType.choices)
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='document_scans')
    
    # File fields
    original_image = models.ImageField(upload_to='documents/originals/')
    processed_image = models.ImageField(upload_to='documents/processed/', null=True, blank=True)
    
    # Processing status
    status = models.CharField(max_length=20, choices=ProcessingStatus.choices, default=ProcessingStatus.UPLOADED)
    processing_started_at = models.DateTimeField(null=True, blank=True)
    processing_completed_at = models.DateTimeField(null=True, blank=True)
    
    # OCR Results (JSON field to store extracted data)
    extracted_data = models.JSONField(default=dict, blank=True)
    confidence_score = models.FloatField(null=True, blank=True)
    
    # Validation
    is_validated = models.BooleanField(default=False)
    validation_errors = models.JSONField(default=list, blank=True)
    validated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='validated_scans')
    validated_at = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'document_scans'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.document_type} - {self.scan_id}"


class BillScan(models.Model):
    """Specific model for Bill document scans with extracted fields"""
    document_scan = models.OneToOneField(DocumentScan, on_delete=models.CASCADE, primary_key=True)
    
    # Extracted Bill Data
    supplier_name = models.CharField(max_length=150, blank=True)
    receiver_name = models.CharField(max_length=150, blank=True)
    quantity = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    bag_count = models.IntegerField(null=True, blank=True)
    hsn_code = models.CharField(max_length=50, blank=True)
    rate = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    value_of_supply = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    product_name = models.CharField(max_length=100, blank=True)
    vehicle_number = models.CharField(max_length=20, blank=True)
    sender_gst_number = models.CharField(max_length=50, blank=True)
    receiver_gst_number = models.CharField(max_length=50, blank=True)
    state = models.CharField(max_length=10, blank=True)  # UP or xUP
    scanned_weight = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    
    class Meta:
        db_table = 'bill_scans'


class NineHourScan(models.Model):
    """Specific model for 9-Hour document scans"""
    document_scan = models.OneToOneField(DocumentScan, on_delete=models.CASCADE, primary_key=True)
    
    # Extracted 9-Hour Data
    supplier_name = models.CharField(max_length=150, blank=True)
    receiver_name = models.CharField(max_length=150, blank=True)
    rate = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    sender_mandi_license = models.CharField(max_length=50, blank=True)
    receiver_mandi_license = models.CharField(max_length=50, blank=True)
    weight = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    
    class Meta:
        db_table = 'nine_hour_scans'


class GatePassScan(models.Model):
    """Specific model for Gate Pass document scans"""
    document_scan = models.OneToOneField(DocumentScan, on_delete=models.CASCADE, primary_key=True)
    
    # Extracted Gate Pass Data
    supplier_name = models.CharField(max_length=150, blank=True)
    receiver_name = models.CharField(max_length=150, blank=True)
    rate = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    product_name = models.CharField(max_length=100, blank=True)
    vehicle_number = models.CharField(max_length=20, blank=True)
    weight = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    bag_count = models.IntegerField(null=True, blank=True)
    
    class Meta:
        db_table = 'gate_pass_scans'


class AnuyogPatraScan(models.Model):
    """Specific model for Anuyog Patra document scans"""
    document_scan = models.OneToOneField(DocumentScan, on_delete=models.CASCADE, primary_key=True)
    
    # Extracted Anuyog Patra Data (fields can be added based on document structure)
    supplier_name = models.CharField(max_length=150, blank=True)
    receiver_name = models.CharField(max_length=150, blank=True)
    reference_number = models.CharField(max_length=50, blank=True)
    date_issued = models.DateField(null=True, blank=True)
    additional_data = models.JSONField(default=dict, blank=True)
    
    class Meta:
        db_table = 'anuyog_patra_scans'


class DocumentComparison(models.Model):
    """Model to store comparison results between documents"""
    comparison_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Documents being compared
    bill_scan = models.ForeignKey(BillScan, on_delete=models.CASCADE, null=True, blank=True)
    nine_hour_scan = models.ForeignKey(NineHourScan, on_delete=models.CASCADE, null=True, blank=True)
    gate_pass_scan = models.ForeignKey(GatePassScan, on_delete=models.CASCADE, null=True, blank=True)
    anuyog_patra_scan = models.ForeignKey(AnuyogPatraScan, on_delete=models.CASCADE, null=True, blank=True)
    
    # Comparison results
    comparison_type = models.CharField(max_length=50)  # e.g., "bill_vs_nine_hour", "gate_pass_vs_nine_hour"
    matching_fields = models.JSONField(default=list)
    mismatching_fields = models.JSONField(default=list)
    overall_match_percentage = models.FloatField(default=0.0)
    
    # Status
    can_proceed = models.BooleanField(default=False)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'document_comparisons'
        ordering = ['-created_at']