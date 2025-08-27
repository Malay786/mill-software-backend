from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from django.shortcuts import get_object_or_404
from django.db import transaction
from decimal import Decimal
import time
import uuid

from .models import OCRSession, OCRProcessingLog, DocumentType, ProcessingStatus
from .serializers import (
    OCRSessionSerializer, OCRProcessingLogSerializer, DocumentUploadSerializer,
    OCRSessionDataSerializer, DocumentDataSerializer, ValidationRequestSerializer,
    WeightBridgeEntryRequestSerializer, ValidationResultsSerializer,
    WeightBridgeDataSerializer, ProcessingStatusSerializer,
    QuickScanResponseSerializer, SessionSummarySerializer
)
from .gemini_service import GeminiOCRService
from .database_service import OCRDatabaseService, OCRDataStatus
from .validation_service import OCRValidationService
from apps.core.storage import image_storage_service
from django.contrib.auth import get_user_model

User = get_user_model()


class OCRProcessingViewSet(viewsets.ModelViewSet):
    """
    ViewSet for OCR document processing operations using database storage
    """
    queryset = OCRSession.objects.all()
    serializer_class = OCRSessionSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.database_service = OCRDatabaseService()
        self.validation_service = OCRValidationService()
        self.gemini_service = GeminiOCRService()
    
    def get_queryset(self):
        """Filter sessions by user if not admin"""
        queryset = super().get_queryset()
        if not self.request.user.role == 'ADMIN':
            queryset = queryset.filter(uploaded_by=self.request.user)
        return queryset
    
    @action(detail=False, methods=['post'], url_path='create-session')
    def create_session(self, request):
        """
        Create a new OCR processing session (vehicle number will be extracted from bill)
        """
        try:
            # Create session in database without vehicle number initially
            session_id = self.database_service.create_ocr_session(None, request.user)
            
            # Create session record in database for tracking
            session = OCRSession.objects.create(
                session_id=session_id,
                vehicle_number=None,  # Will be updated after bill scan
                uploaded_by=request.user,
                status=ProcessingStatus.UPLOADED
            )
            
            # Log the activity
            OCRProcessingLog.objects.create(
                session_id=session_id,
                activity_type='session_created',
                status=ProcessingStatus.UPLOADED,
                success=True
            )
            
            return Response({
                'success': True,
                'message': 'OCR session created successfully. Please scan bill document first to extract vehicle number.',
                'data': {
                    'session_id': session_id,
                    'vehicle_number': None,
                    'status': ProcessingStatus.UPLOADED,
                    'next_step': 'Scan bill document to extract vehicle number'
                }
            }, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response({
                'success': False,
                'error': f'Session creation failed: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    # ==================== BILL SCANNING ENDPOINTS ====================
    
    @action(detail=False, methods=['post'], url_path='scan/bill')
    def scan_bill(self, request):
        """
        Scan and extract bill data (Page 1)
        """
        return self._process_document(request, DocumentType.BILL, 'bill')
    
    @action(detail=False, methods=['post'], url_path='validate/bill')
    def validate_bill(self, request):
        """
        Validate extracted bill data
        """
        return self._validate_document(request, DocumentType.BILL)
    
    @action(detail=False, methods=['post'], url_path='save/bill')
    def save_bill(self, request):
        """
        Temporarily save bill data
        """
        return self._save_document(request, DocumentType.BILL)
    
    # ==================== 9-HOUR DOCUMENT ENDPOINTS ====================
    
    @action(detail=False, methods=['post'], url_path='scan/nine-hour')
    def scan_nine_hour(self, request):
        """
        Scan and extract 9-hour data (Page 2)
        """
        return self._process_document(request, DocumentType.NINE_HOUR, 'nine_hour')
    
    @action(detail=False, methods=['post'], url_path='validate/nine-hour')
    def validate_nine_hour(self, request):
        """
        Validate extracted 9-hour data
        """
        return self._validate_document(request, DocumentType.NINE_HOUR)
    
    @action(detail=False, methods=['post'], url_path='save/nine-hour')
    def save_nine_hour(self, request):
        """
        Temporarily save 9-hour data
        """
        return self._save_document(request, DocumentType.NINE_HOUR)
    
    # ==================== GATE PASS ENDPOINTS ====================
    
    @action(detail=False, methods=['post'], url_path='scan/gate-pass')
    def scan_gate_pass(self, request):
        """
        Scan and extract gate pass data (Page 3)
        """
        return self._process_document(request, DocumentType.GATE_PASS, 'gate_pass')
    
    @action(detail=False, methods=['post'], url_path='validate/gate-pass')
    def validate_gate_pass(self, request):
        """
        Validate extracted gate pass data
        """
        return self._validate_document(request, DocumentType.GATE_PASS)
    
    @action(detail=False, methods=['post'], url_path='save/gate-pass')
    def save_gate_pass(self, request):
        """
        Temporarily save gate pass data
        """
        return self._save_document(request, DocumentType.GATE_PASS)
    
    # ==================== ANUYOG PATRA ENDPOINTS ====================
    
    @action(detail=False, methods=['post'], url_path='scan/anuyog-patra')
    def scan_anuyog_patra(self, request):
        """
        Scan and extract anuyog patra data (Page 4)
        """
        return self._process_document(request, DocumentType.ANUYOG_PATRA, 'anuyog_patra')
    
    @action(detail=False, methods=['post'], url_path='validate/anuyog-patra')
    def validate_anuyog_patra(self, request):
        """
        Validate extracted anuyog patra data
        """
        return self._validate_document(request, DocumentType.ANUYOG_PATRA)
    
    @action(detail=False, methods=['post'], url_path='save/anuyog-patra')
    def save_anuyog_patra(self, request):
        """
        Temporarily save anuyog patra data
        """
        return self._save_document(request, DocumentType.ANUYOG_PATRA)
    
    # ==================== SESSION MANAGEMENT ENDPOINTS ====================
    
    @action(detail=False, methods=['get'], url_path='sessions')
    def get_sessions(self, request):
        """
        Get active document sessions
        """
        try:
            sessions = OCRSession.objects.filter(
                uploaded_by=request.user,
                status__in=[ProcessingStatus.UPLOADED, ProcessingStatus.PROCESSING, ProcessingStatus.COMPLETED]
            ).order_by('-created_at')
            
            serializer = OCRSessionSerializer(sessions, many=True)
            return Response({
                'success': True,
                'data': serializer.data
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'success': False,
                'error': f'Failed to get sessions: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=True, methods=['get'], url_path='session-details')
    def get_session_details(self, request, pk=None):
        """
        Get session details with all document data
        """
        session = self.get_object()
        session_id = session.session_id
        
        try:
            session_data = self.database_service.get_session_data(session_id)
            
            if session_data:
                return Response({
                    'success': True,
                    'data': session_data
                }, status=status.HTTP_200_OK)
            else:
                return Response({
                    'success': False,
                    'error': 'Session data not found'
                }, status=status.HTTP_404_NOT_FOUND)
                
        except Exception as e:
            return Response({
                'success': False,
                'error': f'Failed to retrieve session data: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=True, methods=['delete'], url_path='discard-session')
    def discard_session(self, request, pk=None):
        """
        Discard document session
        """
        session = self.get_object()
        session_id = session.session_id
        
        try:
            # Delete from database
            success = self.database_service.delete_session(session_id)
            
            if success:
                # Delete from database
                session.delete()
                
                return Response({
                    'success': True,
                    'message': 'Session discarded successfully'
                }, status=status.HTTP_200_OK)
            else:
                return Response({
                    'success': False,
                    'error': 'Failed to discard session'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                
        except Exception as e:
            return Response({
                'success': False,
                'error': f'Session discard failed: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    # ==================== WEIGHT BRIDGE ENDPOINTS ====================
    
    @action(detail=False, methods=['post'], url_path='compare-documents')
    def compare_documents(self, request):
        """
        Compare all scanned documents (Page 5)
        """
        print(f"DEBUG: compare_documents - Request data: {request.data}")
        print(f"DEBUG: compare_documents - Request user: {request.user}")
        
        session_id = request.data.get('session_id')
        print(f"DEBUG: compare_documents - Extracted session_id: {session_id}")
        
        if not session_id:
            print(f"DEBUG: compare_documents - No session_id provided")
            return Response({
                'success': False,
                'error': 'Session ID is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        print(f"DEBUG: compare_documents called with session_id: {session_id}")
        
        try:
            # Check if session exists in database first
            session_data = self.database_service.get_session_data(session_id)
            print(f"DEBUG: compare_documents - Session data from database: {session_data is not None}")
            
            if not session_data:
                print(f"DEBUG: compare_documents - Session not found in database")
                return Response({
                    'success': False,
                    'error': 'Session not found'
                }, status=status.HTTP_404_NOT_FOUND)
            
            print(f"DEBUG: compare_documents - Session found, proceeding to validation")
            print(f"DEBUG: compare_documents - Session keys: {list(session_data.keys())}")
            print(f"DEBUG: compare_documents - Documents data keys: {list(session_data.get('documents_data', {}).keys())}")
            
            # Validate session
            print(f"DEBUG: compare_documents - About to call validation_service.validate_session")
            print(f"DEBUG: compare_documents - validation_service object: {self.validation_service}")
            print(f"DEBUG: compare_documents - session_id: {session_id}")
            print(f"DEBUG: compare_documents - request.user: {request.user}")
            
            try:
                validation_result = self.validation_service.validate_session(session_id, request.user)
                print(f"DEBUG: compare_documents - validation_result received: {validation_result}")
            except Exception as validation_error:
                print(f"DEBUG: compare_documents - Exception in validation_service.validate_session: {validation_error}")
                import traceback
                print(f"DEBUG: compare_documents - Validation traceback: {traceback.format_exc()}")
                return Response({
                    'success': False,
                    'error': f'Validation service error: {str(validation_error)}'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
            if validation_result['success']:
                print(f"DEBUG: compare_documents - Validation successful")
                # Update database session status
                try:
                    db_session = OCRSession.objects.get(session_id=session_id)
                    db_session.status = ProcessingStatus.VALIDATED
                    db_session.is_validated = True
                    db_session.validated_by = request.user
                    db_session.save()
                except OCRSession.DoesNotExist:
                    pass  # Session might not exist in database yet
                
                return Response({
                    'success': True,
                    'message': 'Document comparison completed successfully',
                    'data': validation_result['validation_results']
                }, status=status.HTTP_200_OK)
            else:
                print(f"DEBUG: compare_documents - Validation failed: {validation_result['error']}")
                return Response({
                    'success': False,
                    'error': validation_result['error']
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as e:
            print(f"DEBUG: compare_documents - Exception: {e}")
            import traceback
            print(f"DEBUG: compare_documents - Traceback: {traceback.format_exc()}")
            return Response({
                'success': False,
                'error': f'Document comparison failed: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['post'], url_path='finalize-entry')
    def finalize_entry(self, request):
        """
        Finalize and save weight bridge entry
        """
        serializer = WeightBridgeEntryRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                'success': False,
                'error': 'Invalid weight bridge request',
                'details': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        
        session_id = serializer.validated_data['session_id']
        gross_weight = serializer.validated_data['gross_weight']
        tare_weight = serializer.validated_data.get('tare_weight', Decimal('0.00'))
        supplier_id = serializer.validated_data.get('supplier_id', None)
        
        try:
            # Create weight bridge entry
            result = self.validation_service.create_weight_bridge_entry(
                session_id, gross_weight, tare_weight, supplier_id
            )
            
            if result['success']:
                # Update session in database
                session = get_object_or_404(OCRSession, session_id=session_id)
                session.weight_bridge_entry_created = True
                session.weight_bridge_entry_id = result['weight_bridge_entry_id']
                session.save()
                
                # Log weight bridge entry creation
                OCRProcessingLog.objects.create(
                    session_id=session_id,
                    activity_type='weight_bridge_entry_created',
                    status=ProcessingStatus.COMPLETED,
                    success=True
                )
                
                return Response({
                    'success': True,
                    'message': 'Weight bridge entry finalized successfully',
                    'data': {
                        'weight_bridge_entry_id': result['weight_bridge_entry_id'],
                        'net_weight': result['net_weight']
                    }
                }, status=status.HTTP_201_CREATED)
            else:
                return Response({
                    'success': False,
                    'error': result['error']
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as e:
            return Response({
                'success': False,
                'error': f'Weight bridge entry finalization failed: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    # ==================== HELPER METHODS ====================
    
    def _process_document(self, request, document_type, gemini_method):
        """
        Process document with Gemini AI
        """
        start_time = time.time()
        
        serializer = DocumentUploadSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                'success': False,
                'error': 'Invalid upload data',
                'details': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        
        session_id = serializer.validated_data.get('session_id')
        vehicle_number = serializer.validated_data.get('vehicle_number')
        image = serializer.validated_data['image']
        
        try:
            # If no session_id provided, create a new session
            if not session_id:
                session_id = self.database_service.create_ocr_session(None, request.user)
                
                # Session is already created in database by database_service
                session = OCRSession.objects.get(session_id=session_id)
            else:
                # Verify session exists
                session = get_object_or_404(OCRSession, session_id=session_id)
            
            # Update session status
            session.status = ProcessingStatus.PROCESSING
            if document_type not in session.documents_uploaded:
                documents_uploaded = list(session.documents_uploaded)
                documents_uploaded.append(document_type)
                session.documents_uploaded = documents_uploaded
            session.save()
            
            # Save image to storage
            doc_type_map = {
                DocumentType.BILL: 'bill',
                DocumentType.NINE_HOUR: '9r',
                DocumentType.GATE_PASS: 'gatepass',
                DocumentType.ANUYOG_PATRA: 'anugya'
            }
            doc_type = doc_type_map.get(document_type, 'unknown')
            
            # Create a copy of the image file for OCR processing
            from io import BytesIO
            image_copy = BytesIO()
            for chunk in image.chunks():
                image_copy.write(chunk)
            image_copy.seek(0)  # Reset file pointer to beginning
            
            # Save image to storage
            image_save_result = image_storage_service.save_image(session_id, doc_type, image)
            if not image_save_result['success']:
                return Response({
                    'success': False,
                    'error': f'Failed to save image: {image_save_result["error"]}'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
            # Process document with Gemini AI using the copy
            processing_result = self._process_document_with_gemini(document_type, image_copy, gemini_method)
            
            if processing_result['success']:
                # For bill document, extract vehicle number and update session
                if document_type == DocumentType.BILL:
                    extracted_vehicle_number = processing_result['data'].get('vehicle_number')
                    if extracted_vehicle_number:
                        # Update session with extracted vehicle number
                        session.vehicle_number = extracted_vehicle_number
                        session.save()
                        
                        # Update database session with vehicle number
                        self.database_service.update_session_vehicle_number(session_id, extracted_vehicle_number)
                        
                        # Determine if UP vehicle and set required documents
                        is_up_vehicle = self.validation_service._is_up_vehicle(extracted_vehicle_number)
                        required_documents = self.validation_service._get_required_documents(is_up_vehicle)
                        
                        processing_result['data']['is_up_vehicle'] = is_up_vehicle
                        processing_result['data']['required_documents'] = required_documents
                        processing_result['data']['next_steps'] = self._get_next_steps(is_up_vehicle)
                
                # Store document data in database
                success = self.database_service.store_document_data(
                    session_id=session_id,
                    document_type=document_type,
                    extracted_data=processing_result['data'],
                    image_path=str(image),
                    confidence_score=processing_result['confidence_score']
                )
                
                if success:
                    # Update session
                    if document_type not in session.documents_processed:
                        documents_processed = list(session.documents_processed)
                        documents_processed.append(document_type)
                        session.documents_processed = documents_processed
                    session.status = ProcessingStatus.COMPLETED
                    session.save()
                    
                    # Log the activity
                    processing_time = time.time() - start_time
                    OCRProcessingLog.objects.create(
                        session_id=session_id,
                        activity_type='document_processing',
                        document_type=document_type,
                        status=ProcessingStatus.COMPLETED,
                        success=True,
                        processing_time_ms=int(processing_time * 1000),
                        confidence_score=processing_result['confidence_score']
                    )
                    
                    return Response({
                        'success': True,
                        'message': f'{document_type} document processed successfully',
                        'data': {
                            'session_id': session_id,
                            'document_type': document_type,
                            'status': ProcessingStatus.COMPLETED,
                            'confidence_score': processing_result['confidence_score'],
                            'extracted_data': processing_result['data'],
                            'processing_time': round(processing_time, 2),
                            'validation_required': processing_result['confidence_score'] < 85,
                            'vehicle_number': session.vehicle_number,
                            'is_up_vehicle': processing_result['data'].get('is_up_vehicle'),
                            'required_documents': processing_result['data'].get('required_documents'),
                            'next_steps': processing_result['data'].get('next_steps')
                        }
                    }, status=status.HTTP_201_CREATED)
                else:
                    return Response({
                        'success': False,
                        'error': 'Failed to store document data'
                    }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            else:
                # Log error
                OCRProcessingLog.objects.create(
                    session_id=session_id,
                    activity_type='document_processing',
                    document_type=document_type,
                    status=ProcessingStatus.FAILED,
                    success=False,
                    error_message=processing_result['error']
                )
                
                return Response({
                    'success': False,
                    'error': 'OCR processing failed',
                    'details': processing_result['error']
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                
        except Exception as e:
            return Response({
                'success': False,
                'error': f'Document processing failed: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def _process_document_with_gemini(self, document_type: str, image, gemini_method: str):
        """Process document with Gemini AI based on document type"""
        if gemini_method == 'bill':
            return self.gemini_service.process_bill_document(image)
        elif gemini_method == 'nine_hour':
            return self.gemini_service.process_nine_hour_document(image)
        elif gemini_method == 'gate_pass':
            return self.gemini_service.process_gate_pass_document(image)
        elif gemini_method == 'anuyog_patra':
            return self.gemini_service.process_anuyog_patra_document(image)
        else:
            return {
                'success': False,
                'error': f'Unsupported document type: {document_type}'
            }
    
    def _validate_document(self, request, document_type):
        """
        Validate extracted document data
        """
        session_id = request.data.get('session_id')
        
        if not session_id:
            return Response({
                'success': False,
                'error': 'Session ID is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            # Parse form data with bracket notation into nested dictionary
            validation_data = {}
            for key, value in request.data.items():
                if key.startswith('validation_data[') and key.endswith(']'):
                    # Extract field name from bracket notation
                    # Remove 'validation_data[' and ']' - proper way
                    field_name = key.replace('validation_data[', '').replace(']', '')
                    validation_data[field_name] = value
                elif key == 'validation_data' and isinstance(value, dict):
                    # Handle case where validation_data is already a dict
                    validation_data = value
            
            print(f"🔍 Backend - Parsed validation data: {validation_data}")
            
            # Get document data from database
            doc_data = self.database_service.get_document_data(session_id, document_type)
            
            if not doc_data:
                return Response({
                    'success': False,
                    'error': f'{document_type} document not found in session'
                }, status=status.HTTP_404_NOT_FOUND)
            
            # Store validation data separately and mark as validated
            doc_data['validation_data'] = validation_data
            doc_data['is_validated'] = True
            
            # Store updated document data
            success = self.database_service.store_document_data(
                session_id=session_id,
                document_type=document_type,
                extracted_data=doc_data['extracted_data'],
                image_path=doc_data.get('image_path'),
                confidence_score=doc_data.get('confidence_score'),
                validation_data=validation_data,
                is_validated=True
            )
            
            if success:
                return Response({
                    'success': True,
                    'message': f'{document_type} document validated successfully',
                    'data': {
                        'session_id': session_id,
                        'document_type': document_type,
                        'validation_data': validation_data,
                        'is_validated': True
                    }
                }, status=status.HTTP_200_OK)
            else:
                return Response({
                    'success': False,
                    'error': 'Failed to save validated data'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                
        except Exception as e:
            return Response({
                'success': False,
                'error': f'Document validation failed: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def _save_document(self, request, document_type):
        """
        Temporarily save document data
        """
        session_id = request.data.get('session_id')
        
        if not session_id:
            return Response({
                'success': False,
                'error': 'Session ID is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            # Parse form data with bracket notation into nested dictionary
            extracted_data = {}
            for key, value in request.data.items():
                if key.startswith('extracted_data[') and key.endswith(']'):
                    # Extract field name from bracket notation
                    # Remove 'extracted_data[' and ']' - proper way
                    field_name = key.replace('extracted_data[', '').replace(']', '')
                    extracted_data[field_name] = value
                elif key == 'extracted_data' and isinstance(value, dict):
                    # Handle case where extracted_data is already a dict
                    extracted_data = value
            
            print(f"🔍 Backend - Parsed extracted data: {extracted_data}")
            
            # Store document data in database
            success = self.database_service.store_document_data(
                session_id=session_id,
                document_type=document_type,
                extracted_data=extracted_data,
                confidence_score=request.data.get('confidence_score', 0)
            )
            
            if success:
                # For bill document, update session vehicle number if present
                if document_type == DocumentType.BILL and extracted_data.get('vehicle_number'):
                    vehicle_number = extracted_data['vehicle_number']
                    self.database_service.update_session_vehicle_number(session_id, vehicle_number)
                    
                    # Also update database session
                    try:
                        db_session = OCRSession.objects.get(session_id=session_id)
                        db_session.vehicle_number = vehicle_number
                        db_session.save()
                    except OCRSession.DoesNotExist:
                        pass  # Session might not exist in database yet
                
                return Response({
                    'success': True,
                    'message': f'{document_type} document saved successfully',
                    'data': {
                        'session_id': session_id,
                        'document_type': document_type,
                        'saved_data': extracted_data
                    }
                }, status=status.HTTP_200_OK)
            else:
                return Response({
                    'success': False,
                    'error': 'Failed to save document data'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                
        except Exception as e:
            return Response({
                'success': False,
                'error': f'Document save failed: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def _get_next_steps(self, is_up_vehicle):
        """Get next steps based on vehicle type"""
        if is_up_vehicle:
            return [
                "Scan 9-Hour document",
                "Scan Gate Pass document",
                "Compare all documents",
                "Finalize weight bridge entry"
            ]
        else:
            return [
                "Scan Anuyog Patra document",
                "Compare all documents",
                "Finalize weight bridge entry"
            ]