from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from django.shortcuts import get_object_or_404
from django.db import transaction
import time

from .models import (
    DocumentScan, BillScan, NineHourScan, GatePassScan, 
    AnuyogPatraScan, DocumentComparison, DocumentType, ProcessingStatus
)
from .serializers import (
    DocumentScanSerializer, BillScanSerializer, NineHourScanSerializer,
    GatePassScanSerializer, AnuyogPatraScanSerializer, DocumentUploadSerializer,
    DocumentValidationSerializer, DocumentComparisonSerializer, ComparisonRequestSerializer,
    QuickScanResponseSerializer, ProcessingStatusSerializer
)
from .gemini_service import GeminiOCRService


class OCRProcessingViewSet(viewsets.ModelViewSet):
    """
    ViewSet for OCR document processing operations
    """
    queryset = DocumentScan.objects.all()
    serializer_class = DocumentScanSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    
    def get_queryset(self):
        """Filter documents by user if not admin"""
        queryset = super().get_queryset()
        if not self.request.user.role == 'ADMIN':
            queryset = queryset.filter(uploaded_by=self.request.user)
        return queryset
    
    @action(detail=False, methods=['post'], url_path='scan-bill')
    def scan_bill(self, request):
        """
        Scan and process Bill document
        """
        start_time = time.time()
        
        serializer = DocumentUploadSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                'success': False,
                'error': 'Invalid upload data',
                'details': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Validate document type
        if serializer.validated_data['document_type'] != DocumentType.BILL:
            return Response({
                'success': False,
                'error': 'Document type must be BILL for this endpoint'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            with transaction.atomic():
                # Create DocumentScan record
                document_scan = DocumentScan.objects.create(
                    document_type=DocumentType.BILL,
                    uploaded_by=request.user,
                    original_image=serializer.validated_data['image'],
                    status=ProcessingStatus.PROCESSING,
                    processing_started_at=timezone.now()
                )
                
                # Process with Gemini AI
                gemini_service = GeminiOCRService()
                result = gemini_service.process_bill_document(serializer.validated_data['image'])
                
                if result['success']:
                    # Update document scan with results
                    document_scan.extracted_data = result['data']
                    document_scan.confidence_score = result['confidence_score']
                    document_scan.status = ProcessingStatus.COMPLETED
                    document_scan.processing_completed_at = timezone.now()
                    document_scan.save()
                    
                    # Create BillScan record
                    bill_data = result['data']
                    bill_scan = BillScan.objects.create(
                        document_scan=document_scan,
                        supplier_name=bill_data.get('supplier_name', ''),
                        receiver_name=bill_data.get('receiver_name', ''),
                        quantity=bill_data.get('quantity'),
                        bag_count=bill_data.get('bag_count'),
                        hsn_code=bill_data.get('hsn_code', ''),
                        rate=bill_data.get('rate'),
                        value_of_supply=bill_data.get('value_of_supply'),
                        product_name=bill_data.get('product_name', ''),
                        vehicle_number=bill_data.get('vehicle_number', ''),
                        sender_gst_number=bill_data.get('sender_gst_number', ''),
                        receiver_gst_number=bill_data.get('receiver_gst_number', ''),
                        state=bill_data.get('state', ''),
                        scanned_weight=bill_data.get('scanned_weight')
                    )
                    
                    processing_time = time.time() - start_time
                    
                    return Response({
                        'success': True,
                        'message': 'Bill processed successfully',
                        'data': {
                            'scan_id': document_scan.scan_id,
                            'document_type': document_scan.document_type,
                            'status': document_scan.status,
                            'confidence_score': document_scan.confidence_score,
                            'extracted_data': document_scan.extracted_data,
                            'processing_time': round(processing_time, 2),
                            'validation_required': document_scan.confidence_score < 85,
                            'detailed_results': BillScanSerializer(bill_scan).data
                        }
                    }, status=status.HTTP_201_CREATED)
                
                else:
                    # Update with error status
                    document_scan.status = ProcessingStatus.FAILED
                    document_scan.validation_errors = [result['error']]
                    document_scan.processing_completed_at = timezone.now()
                    document_scan.save()
                    
                    return Response({
                        'success': False,
                        'error': 'OCR processing failed',
                        'details': result['error']
                    }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                    
        except Exception as e:
            return Response({
                'success': False,
                'error': f'Document processing failed: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['post'], url_path='scan-nine-hour')
    def scan_nine_hour(self, request):
        """
        Scan and process 9-Hour document
        """
        start_time = time.time()
        
        serializer = DocumentUploadSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                'success': False,
                'error': 'Invalid upload data',
                'details': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if serializer.validated_data['document_type'] != DocumentType.NINE_HOUR:
            return Response({
                'success': False,
                'error': 'Document type must be NINE_HOUR for this endpoint'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            with transaction.atomic():
                document_scan = DocumentScan.objects.create(
                    document_type=DocumentType.NINE_HOUR,
                    uploaded_by=request.user,
                    original_image=serializer.validated_data['image'],
                    status=ProcessingStatus.PROCESSING,
                    processing_started_at=timezone.now()
                )
                
                gemini_service = GeminiOCRService()
                result = gemini_service.process_nine_hour_document(serializer.validated_data['image'])
                
                if result['success']:
                    document_scan.extracted_data = result['data']
                    document_scan.confidence_score = result['confidence_score']
                    document_scan.status = ProcessingStatus.COMPLETED
                    document_scan.processing_completed_at = timezone.now()
                    document_scan.save()
                    
                    nine_hour_data = result['data']
                    nine_hour_scan = NineHourScan.objects.create(
                        document_scan=document_scan,
                        supplier_name=nine_hour_data.get('supplier_name', ''),
                        receiver_name=nine_hour_data.get('receiver_name', ''),
                        rate=nine_hour_data.get('rate'),
                        total_amount=nine_hour_data.get('total_amount'),
                        sender_mandi_license=nine_hour_data.get('sender_mandi_license', ''),
                        receiver_mandi_license=nine_hour_data.get('receiver_mandi_license', ''),
                        weight=nine_hour_data.get('weight')
                    )
                    
                    processing_time = time.time() - start_time
                    
                    return Response({
                        'success': True,
                        'message': '9-Hour document processed successfully',
                        'data': {
                            'scan_id': document_scan.scan_id,
                            'document_type': document_scan.document_type,
                            'status': document_scan.status,
                            'confidence_score': document_scan.confidence_score,
                            'extracted_data': document_scan.extracted_data,
                            'processing_time': round(processing_time, 2),
                            'validation_required': document_scan.confidence_score < 85,
                            'detailed_results': NineHourScanSerializer(nine_hour_scan).data
                        }
                    }, status=status.HTTP_201_CREATED)
                
                else:
                    document_scan.status = ProcessingStatus.FAILED
                    document_scan.validation_errors = [result['error']]
                    document_scan.processing_completed_at = timezone.now()
                    document_scan.save()
                    
                    return Response({
                        'success': False,
                        'error': 'OCR processing failed',
                        'details': result['error']
                    }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                    
        except Exception as e:
            return Response({
                'success': False,
                'error': f'Document processing failed: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['post'], url_path='scan-gate-pass')
    def scan_gate_pass(self, request):
        """
        Scan and process Gate Pass document
        """
        start_time = time.time()
        
        serializer = DocumentUploadSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                'success': False,
                'error': 'Invalid upload data',
                'details': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if serializer.validated_data['document_type'] != DocumentType.GATE_PASS:
            return Response({
                'success': False,
                'error': 'Document type must be GATE_PASS for this endpoint'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            with transaction.atomic():
                document_scan = DocumentScan.objects.create(
                    document_type=DocumentType.GATE_PASS,
                    uploaded_by=request.user,
                    original_image=serializer.validated_data['image'],
                    status=ProcessingStatus.PROCESSING,
                    processing_started_at=timezone.now()
                )
                
                gemini_service = GeminiOCRService()
                result = gemini_service.process_gate_pass_document(serializer.validated_data['image'])
                
                if result['success']:
                    document_scan.extracted_data = result['data']
                    document_scan.confidence_score = result['confidence_score']
                    document_scan.status = ProcessingStatus.COMPLETED
                    document_scan.processing_completed_at = timezone.now()
                    document_scan.save()
                    
                    gate_pass_data = result['data']
                    gate_pass_scan = GatePassScan.objects.create(
                        document_scan=document_scan,
                        supplier_name=gate_pass_data.get('supplier_name', ''),
                        receiver_name=gate_pass_data.get('receiver_name', ''),
                        rate=gate_pass_data.get('rate'),
                        total_amount=gate_pass_data.get('total_amount'),
                        product_name=gate_pass_data.get('product_name', ''),
                        vehicle_number=gate_pass_data.get('vehicle_number', ''),
                        weight=gate_pass_data.get('weight'),
                        bag_count=gate_pass_data.get('bag_count')
                    )
                    
                    processing_time = time.time() - start_time
                    
                    return Response({
                        'success': True,
                        'message': 'Gate Pass processed successfully',
                        'data': {
                            'scan_id': document_scan.scan_id,
                            'document_type': document_scan.document_type,
                            'status': document_scan.status,
                            'confidence_score': document_scan.confidence_score,
                            'extracted_data': document_scan.extracted_data,
                            'processing_time': round(processing_time, 2),
                            'validation_required': document_scan.confidence_score < 85,
                            'detailed_results': GatePassScanSerializer(gate_pass_scan).data
                        }
                    }, status=status.HTTP_201_CREATED)
                
                else:
                    document_scan.status = ProcessingStatus.FAILED
                    document_scan.validation_errors = [result['error']]
                    document_scan.processing_completed_at = timezone.now()
                    document_scan.save()
                    
                    return Response({
                        'success': False,
                        'error': 'OCR processing failed',
                        'details': result['error']
                    }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                    
        except Exception as e:
            return Response({
                'success': False,
                'error': f'Document processing failed: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['post'], url_path='scan-anuyog-patra')
    def scan_anuyog_patra(self, request):
        """
        Scan and process Anuyog Patra document
        """
        start_time = time.time()
        
        serializer = DocumentUploadSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                'success': False,
                'error': 'Invalid upload data',
                'details': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if serializer.validated_data['document_type'] != DocumentType.ANUYOG_PATRA:
            return Response({
                'success': False,
                'error': 'Document type must be ANUYOG_PATRA for this endpoint'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            with transaction.atomic():
                document_scan = DocumentScan.objects.create(
                    document_type=DocumentType.ANUYOG_PATRA,
                    uploaded_by=request.user,
                    original_image=serializer.validated_data['image'],
                    status=ProcessingStatus.PROCESSING,
                    processing_started_at=timezone.now()
                )
                
                gemini_service = GeminiOCRService()
                result = gemini_service.process_anuyog_patra_document(serializer.validated_data['image'])
                
                if result['success']:
                    document_scan.extracted_data = result['data']
                    document_scan.confidence_score = result['confidence_score']
                    document_scan.status = ProcessingStatus.COMPLETED
                    document_scan.processing_completed_at = timezone.now()
                    document_scan.save()
                    
                    anuyog_data = result['data']
                    anuyog_scan = AnuyogPatraScan.objects.create(
                        document_scan=document_scan,
                        supplier_name=anuyog_data.get('supplier_name', ''),
                        receiver_name=anuyog_data.get('receiver_name', ''),
                        reference_number=anuyog_data.get('reference_number', ''),
                        date_issued=anuyog_data.get('date_issued'),
                        additional_data=anuyog_data.get('additional_data', {})
                    )
                    
                    processing_time = time.time() - start_time
                    
                    return Response({
                        'success': True,
                        'message': 'Anuyog Patra processed successfully',
                        'data': {
                            'scan_id': document_scan.scan_id,
                            'document_type': document_scan.document_type,
                            'status': document_scan.status,
                            'confidence_score': document_scan.confidence_score,
                            'extracted_data': document_scan.extracted_data,
                            'processing_time': round(processing_time, 2),
                            'validation_required': document_scan.confidence_score < 85,
                            'detailed_results': AnuyogPatraScanSerializer(anuyog_scan).data
                        }
                    }, status=status.HTTP_201_CREATED)
                
                else:
                    document_scan.status = ProcessingStatus.FAILED
                    document_scan.validation_errors = [result['error']]
                    document_scan.processing_completed_at = timezone.now()
                    document_scan.save()
                    
                    return Response({
                        'success': False,
                        'error': 'OCR processing failed',
                        'details': result['error']
                    }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                    
        except Exception as e:
            return Response({
                'success': False,
                'error': f'Document processing failed: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['post'], url_path='compare-documents')
    def compare_documents(self, request):
        """
        Compare two documents and return matching/mismatching fields
        """
        serializer = ComparisonRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                'success': False,
                'error': 'Invalid comparison request',
                'details': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            # Get document scans
            scan1 = get_object_or_404(DocumentScan, scan_id=serializer.validated_data['scan_id_1'])
            scan2 = get_object_or_404(DocumentScan, scan_id=serializer.validated_data['scan_id_2'])
            
            # Verify document types match the request
            if scan1.document_type != serializer.validated_data['document_type_1']:
                return Response({
                    'success': False,
                    'error': f'Document 1 type mismatch. Expected {serializer.validated_data["document_type_1"]}, got {scan1.document_type}'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            if scan2.document_type != serializer.validated_data['document_type_2']:
                return Response({
                    'success': False,
                    'error': f'Document 2 type mismatch. Expected {serializer.validated_data["document_type_2"]}, got {scan2.document_type}'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Define comparison fields based on document types
            comparison_fields = self._get_comparison_fields(scan1.document_type, scan2.document_type)
            
            # Perform comparison
            gemini_service = GeminiOCRService()
            comparison_result = gemini_service.compare_documents(
                scan1.extracted_data, 
                scan2.extracted_data, 
                comparison_fields
            )
            
            # Create comparison record
            comparison_type = f"{scan1.document_type.lower()}_vs_{scan2.document_type.lower()}"
            
            comparison = DocumentComparison.objects.create(
                comparison_type=comparison_type,
                matching_fields=comparison_result['matching_fields'],
                mismatching_fields=comparison_result['mismatching_fields'],
                overall_match_percentage=comparison_result['match_percentage'],
                can_proceed=comparison_result['can_proceed']
            )
            
            # Link documents to comparison
            if scan1.document_type == DocumentType.BILL:
                comparison.bill_scan = BillScan.objects.get(document_scan=scan1)
            elif scan1.document_type == DocumentType.NINE_HOUR:
                comparison.nine_hour_scan = NineHourScan.objects.get(document_scan=scan1)
            elif scan1.document_type == DocumentType.GATE_PASS:
                comparison.gate_pass_scan = GatePassScan.objects.get(document_scan=scan1)
            elif scan1.document_type == DocumentType.ANUYOG_PATRA:
                comparison.anuyog_patra_scan = AnuyogPatraScan.objects.get(document_scan=scan1)
            
            if scan2.document_type == DocumentType.BILL:
                comparison.bill_scan = BillScan.objects.get(document_scan=scan2)
            elif scan2.document_type == DocumentType.NINE_HOUR:
                comparison.nine_hour_scan = NineHourScan.objects.get(document_scan=scan2)
            elif scan2.document_type == DocumentType.GATE_PASS:
                comparison.gate_pass_scan = GatePassScan.objects.get(document_scan=scan2)
            elif scan2.document_type == DocumentType.ANUYOG_PATRA:
                comparison.anuyog_patra_scan = AnuyogPatraScan.objects.get(document_scan=scan2)
            
            comparison.save()
            
            return Response({
                'success': True,
                'message': 'Document comparison completed',
                'data': {
                    'comparison_id': comparison.comparison_id,
                    'comparison_type': comparison.comparison_type,
                    'matching_fields': comparison.matching_fields,
                    'mismatching_fields': comparison.mismatching_fields,
                    'match_percentage': comparison.overall_match_percentage,
                    'can_proceed': comparison.can_proceed,
                    'recommendation': 'Proceed to next step' if comparison.can_proceed else 'Review mismatching fields before proceeding'
                }
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'success': False,
                'error': f'Comparison failed: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=True, methods=['post'], url_path='validate')
    def validate_document(self, request, pk=None):
        """
        Validate extracted document data
        """
        document_scan = self.get_object()
        
        serializer = DocumentValidationSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                'success': False,
                'error': 'Invalid validation data',
                'details': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            # Update document with validation results
            document_scan.is_validated = serializer.validated_data['is_approved']
            document_scan.validated_by = request.user
            document_scan.validated_at = timezone.now()
            
            if serializer.validated_data['is_approved']:
                document_scan.status = ProcessingStatus.VALIDATED
                # Update extracted data with validated data
                document_scan.extracted_data.update(serializer.validated_data['validation_data'])
            else:
                comments = serializer.validated_data.get('comments', '')
                document_scan.validation_errors.append(f"Validation failed: {comments}")
            
            document_scan.save()
            
            return Response({
                'success': True,
                'message': 'Document validation completed',
                'data': {
                    'scan_id': document_scan.scan_id,
                    'status': document_scan.status,
                    'is_validated': document_scan.is_validated,
                    'validated_by': document_scan.validated_by.name if document_scan.validated_by else None,
                    'validated_at': document_scan.validated_at
                }
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'success': False,
                'error': f'Validation failed: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=True, methods=['get'], url_path='status')
    def get_processing_status(self, request, pk=None):
        """
        Get processing status of a document
        """
        document_scan = self.get_object()
        
        # Calculate progress percentage
        progress_map = {
            ProcessingStatus.UPLOADED: 10,
            ProcessingStatus.PROCESSING: 50,
            ProcessingStatus.COMPLETED: 90,
            ProcessingStatus.VALIDATED: 100,
            ProcessingStatus.FAILED: 0
        }
        
        return Response({
            'success': True,
            'data': {
                'scan_id': document_scan.scan_id,
                'status': document_scan.status,
                'progress_percentage': progress_map.get(document_scan.status, 0),
                'confidence_score': document_scan.confidence_score,
                'processing_started_at': document_scan.processing_started_at,
                'processing_completed_at': document_scan.processing_completed_at,
                'validation_errors': document_scan.validation_errors,
                'estimated_completion': None  # Can be calculated based on average processing time
            }
        }, status=status.HTTP_200_OK)
    
    def _get_comparison_fields(self, doc_type_1, doc_type_2):
        """
        Get comparison fields based on document types
        """
        # Bill vs 9-Hour comparison fields
        bill_nine_hour_fields = [
            'supplier_name', 'receiver_name', 'rate', 'total_amount', 'weight'
        ]
        
        # Gate Pass vs 9-Hour comparison fields  
        gate_pass_nine_hour_fields = [
            'supplier_name', 'receiver_name', 'rate', 'total_amount', 'weight'
        ]
        
        # Generic fields for other comparisons
        generic_fields = ['supplier_name', 'receiver_name']
        
        if (doc_type_1 == DocumentType.BILL and doc_type_2 == DocumentType.NINE_HOUR) or \
           (doc_type_1 == DocumentType.NINE_HOUR and doc_type_2 == DocumentType.BILL):
            return bill_nine_hour_fields
        elif (doc_type_1 == DocumentType.GATE_PASS and doc_type_2 == DocumentType.NINE_HOUR) or \
             (doc_type_1 == DocumentType.NINE_HOUR and doc_type_2 == DocumentType.GATE_PASS):
            return gate_pass_nine_hour_fields
        else:
            return generic_fields