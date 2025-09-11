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
    ValidationResultsSerializer, ProcessingStatusSerializer,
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
        # Cache for temp-to-UUID session mappings (in-memory cache for request scope)
        self._session_id_cache = {}
    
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
            
            # Get the session that was created by database_service
            session = OCRSession.objects.get(session_id=session_id)
            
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
        Validate extracted bill data or create session from manual entry
        """
        # Ensure we have a valid session ID early
        session_id = request.data.get('session_id', '')
        
        # For bill validation, maintain existing behavior
        if session_id.startswith('temp-'):
            # This is manual entry, create actual session and store data
            return self._handle_manual_bill_entry(request)
        else:
            # This is validation of scanned document - ensure session ID is valid
            valid_session_id = self._ensure_valid_session_id(session_id, request)
            
            # Note: We'll pass the valid_session_id directly to the methods instead of modifying request.data
            
            return self._validate_document(request, DocumentType.BILL, valid_session_id)
    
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
        Validate extracted 9-hour data or create session from manual entry
        """
        # Ensure we have a valid session ID early
        session_id = request.data.get('session_id', '')
        valid_session_id = self._ensure_valid_session_id(session_id, request)
        
        # Note: We'll pass the valid_session_id directly to the methods instead of modifying request.data
        
        # Check if this is a manual entry (original temp session ID)
        if session_id.startswith('temp-9hour-'):
            # This is manual entry, create actual session and store data
            return self._handle_manual_document_entry(request, DocumentType.NINE_HOUR)
        else:
            # This is validation of scanned document
            return self._validate_document(request, DocumentType.NINE_HOUR, valid_session_id)
    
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
        Validate extracted gate pass data or create session from manual entry
        """
        # Ensure we have a valid session ID early
        session_id = request.data.get('session_id', '')
        valid_session_id = self._ensure_valid_session_id(session_id, request)
        
        # Note: We'll pass the valid_session_id directly to the methods instead of modifying request.data
        
        # Check if this is a manual entry (original temp session ID)
        if session_id.startswith('temp-gatepass-'):
            # This is manual entry, create actual session and store data
            return self._handle_manual_document_entry(request, DocumentType.GATE_PASS)
        else:
            # This is validation of scanned document
            return self._validate_document(request, DocumentType.GATE_PASS, valid_session_id)
    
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
        Validate extracted anuyog patra data or create session from manual entry
        """
        # Ensure we have a valid session ID early
        session_id = request.data.get('session_id', '')
        valid_session_id = self._ensure_valid_session_id(session_id, request)
        
        # Note: We'll pass the valid_session_id directly to the methods instead of modifying request.data
        
        # Check if this is a manual entry (original temp session ID)
        if session_id.startswith('temp-anugya-'):
            # This is manual entry, create actual session and store data
            return self._handle_manual_document_entry(request, DocumentType.ANUYOG_PATRA)
        else:
            # This is validation of scanned document
            return self._validate_document(request, DocumentType.ANUYOG_PATRA, valid_session_id)
    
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
        Discard document session and clean up all associated images from S3/local storage
        """
        session = self.get_object()
        session_id = session.session_id
        
        try:
            # First, delete all session images from S3/local storage
            try:
                image_storage_service._delete_session_images(session_id)
                print(f"Successfully deleted images for session {session_id}")
            except Exception as img_error:
                print(f"Warning: Failed to delete images for session {session_id}: {img_error}")
                # Continue with session deletion even if image deletion fails
            
            # Delete from database service (Redis replacement)
            success = self.database_service.delete_session(session_id)
            
            if success:
                # Delete from database
                session.delete()
                
                return Response({
                    'success': True,
                    'message': 'Session and associated images discarded successfully'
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
    
    @action(detail=False, methods=['post'], url_path='cleanup-session')
    def cleanup_session(self, request):
        """
        Clean up session data and images when modal is closed
        This is a lightweight cleanup that can be called when user closes the modal
        """
        session_id = request.data.get('session_id')
        
        if not session_id:
            return Response({
                'success': False,
                'error': 'Session ID is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            # Check if session exists
            session = OCRSession.objects.filter(session_id=session_id).first()
            
            if session:
                # Only cleanup if session hasn't been finalized (not yet sent to weight bridge)
                if session.status not in [ProcessingStatus.READY_FOR_WEIGHT_BRIDGE]:
                    # Delete all session images from S3/local storage
                    try:
                        image_storage_service._delete_session_images(session_id)
                        print(f"Successfully deleted images for session {session_id}")
                    except Exception as img_error:
                        print(f"Warning: Failed to delete images for session {session_id}: {img_error}")
                    
                    # Delete from database service
                    self.database_service.delete_session(session_id)
                    
                    # Delete from database
                    session.delete()
                    
                    return Response({
                        'success': True,
                        'message': 'Session cleaned up successfully'
                    }, status=status.HTTP_200_OK)
                else:
                    return Response({
                        'success': False,
                        'message': 'Session is already finalized and cannot be cleaned up'
                    }, status=status.HTTP_200_OK)
            else:
                # Session doesn't exist, consider it already cleaned
                return Response({
                    'success': True,
                    'message': 'Session already cleaned or does not exist'
                }, status=status.HTTP_200_OK)
                
        except Exception as e:
            return Response({
                'success': False,
                'error': f'Session cleanup failed: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    # ==================== HELPER METHODS ====================
    
    def _ensure_valid_session_id(self, session_id: str, request) -> str:
        """
        Ensure we have a valid UUID session ID, converting temp IDs if needed
        Returns the final session ID to use throughout the flow
        """
        if not session_id:
            return session_id
            
        # If it's already a valid UUID, check if session exists
        if not session_id.startswith('temp-'):
            try:
                # Check if session exists
                OCRSession.objects.get(session_id=session_id)
                return session_id
            except OCRSession.DoesNotExist:
                print(f"🔍 Backend - Session {session_id} doesn't exist but is valid UUID format")
                return session_id
            
        # If it's a temp session ID, convert to proper UUID and create session
        if session_id.startswith('temp-'):
            # Check if we already have a mapping for this temp ID
            if session_id in self._session_id_cache:
                cached_uuid = self._session_id_cache[session_id]
                print(f"🔍 Backend - Using cached UUID {cached_uuid} for temp session {session_id}")
                return cached_uuid
            
            import uuid
            new_session_id = str(uuid.uuid4())
            print(f"🔍 Backend - Converting temp session {session_id} to UUID {new_session_id}")
            
            # Create the session immediately with the new UUID
            try:
                session = OCRSession.objects.create(
                    session_id=new_session_id,
                    uploaded_by=request.user,
                    status=ProcessingStatus.UPLOADED
                )
                print(f"🔍 Backend - Created new session {new_session_id}")
                
                # Cache the mapping for consistency in this request flow
                self._session_id_cache[session_id] = new_session_id
                
                return new_session_id
            except Exception as e:
                print(f"🔍 Backend - Error creating session {new_session_id}: {e}")
                return session_id
        
        return session_id
    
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
                
                # Get the session that was created by database_service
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
            
            # Save image to storage - check if this is a reupload
            existing_doc_data = self.database_service.get_document_data(session_id, document_type)
            if existing_doc_data:
                # This is a reupload - replace the existing image
                image_save_result = image_storage_service.replace_image(session_id, doc_type, image)
                print(f"Replacing existing {document_type} image for session {session_id}")
            else:
                # This is a new upload - save normally
                image_save_result = image_storage_service.save_image(session_id, doc_type, image)
                print(f"Saving new {document_type} image for session {session_id}")
            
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
                    image_path=image_save_result['file_path'],  # Use the actual saved file path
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
                            'document_type': processing_result['data'].get('document_type', ''),  # OCR detected type
                            'expected_document_type': document_type,  # What we expected based on the endpoint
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
    
    def _validate_document(self, request, document_type, session_id=None):
        """
        Validate extracted document data
        """
        if session_id is None:
            session_id = request.data.get('session_id')
        
        if not session_id:
            return Response({
                'success': False,
                'error': 'Session ID is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        print(f"🔍 Backend _validate_document - session_id: {session_id}, document_type: {document_type}")
        print(f"🔍 Backend _validate_document - session_id type: {type(session_id)}, length: {len(session_id)}")
        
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
                # This is likely manual entry - create document data from validation data
                print(f"🔍 Backend - No existing doc_data, creating from validation_data for manual entry")
                extracted_data = self._build_extracted_data_for_document_type(validation_data, document_type)
                print(f"🔍 Backend - Built extracted_data: {extracted_data}")
                doc_data = {
                    'extracted_data': extracted_data,
                    'image_path': None,  # No image for manual entry
                    'confidence_score': 100,  # Manual entry has full confidence
                    'validation_data': validation_data,
                    'is_validated': True
                }
            else:
                # Store validation data separately and mark as validated
                doc_data['validation_data'] = validation_data
                doc_data['is_validated'] = True
            
            # Session should exist at this point (handled by early validation)
            try:
                session = OCRSession.objects.get(session_id=session_id)
                print(f"🔍 Backend - Found existing session: {session_id}")
            except OCRSession.DoesNotExist:
                print(f"🔍 Backend - Session {session_id} not found, creating fallback session")
                # Fallback session creation (should rarely happen now)
                session = OCRSession.objects.create(
                    session_id=session_id,
                    uploaded_by=request.user,
                    status=ProcessingStatus.UPLOADED
                )
            
            # Store updated document data
            print(f"🔍 Backend - About to store document data:")
            print(f"    session_id: {session_id}")
            print(f"    document_type: {document_type}")
            print(f"    extracted_data keys: {list(doc_data['extracted_data'].keys()) if doc_data.get('extracted_data') else 'None'}")
            print(f"    image_path: {doc_data.get('image_path')}")
            print(f"    confidence_score: {doc_data.get('confidence_score', 100)}")
            
            success = self.database_service.store_document_data(
                session_id=session_id,
                document_type=document_type,
                extracted_data=doc_data['extracted_data'],
                image_path=doc_data.get('image_path'),
                confidence_score=doc_data.get('confidence_score', 100),
                validation_data=validation_data,
                is_validated=True
            )
            
            print(f"🔍 Backend - store_document_data returned: {success}")
            
            if success:
                # Update session to mark document as uploaded and processed (for manual entries)
                try:
                    session = OCRSession.objects.get(session_id=session_id)
                except OCRSession.DoesNotExist:
                    # Create session if it doesn't exist (for manual entry with regular session IDs)
                    session = OCRSession.objects.create(
                        session_id=session_id,
                        uploaded_by=request.user,
                        status=ProcessingStatus.UPLOADED
                    )
                
                # Add document to uploaded and processed lists if not already there
                if document_type not in session.documents_uploaded:
                    documents_uploaded = list(session.documents_uploaded) if session.documents_uploaded else []
                    documents_uploaded.append(document_type)
                    session.documents_uploaded = documents_uploaded
                
                if document_type not in session.documents_processed:
                    documents_processed = list(session.documents_processed) if session.documents_processed else []
                    documents_processed.append(document_type)
                    session.documents_processed = documents_processed
                
                # Update session status and validation info
                session.status = ProcessingStatus.COMPLETED
                session.is_validated = True
                session.validated_by = request.user
                session.validated_at = timezone.now()
                session.save()
                
                return Response({
                    'success': True,
                    'message': f'{document_type} document validated successfully',
                    'data': {
                        'session_id': session_id,  # This will be the UUID if temp session was converted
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
    
    def _handle_manual_bill_entry(self, request):
        """
        Handle manual bill entry without file upload
        """
        try:
            # Parse validation data
            validation_data = {}
            for key, value in request.data.items():
                if key.startswith('validation_data[') and key.endswith(']'):
                    field_name = key.replace('validation_data[', '').replace(']', '')
                    validation_data[field_name] = value
                elif key == 'validation_data' and isinstance(value, dict):
                    validation_data = value
            
            # Extract vehicle number first (needed for all paths)
            vehicle_number = validation_data.get('vehicle_number', '')
            
            # Get the temp session ID and convert to proper UUID (same as other documents)
            temp_session_id = request.data.get('session_id', '')
            if temp_session_id.startswith('temp-'):
                # Use the same session ID conversion logic for consistency
                session_id = self._ensure_valid_session_id(temp_session_id, request)
                session = OCRSession.objects.get(session_id=session_id)
                print(f"🔍 Backend - Manual bill entry using converted session {session_id}")
            else:
                # Fallback - create new session (shouldn't happen for manual bill entry)
                session_id = self.database_service.create_ocr_session(vehicle_number, request.user)
                session = OCRSession.objects.get(session_id=session_id)
                print(f"🔍 Backend - Manual bill entry created new session {session_id}")
            
            # Update session with extracted vehicle number and determine type
            is_up_vehicle = None
            required_documents = []
            
            if vehicle_number:
                session.vehicle_number = vehicle_number
                
                # Determine if UP vehicle and set required documents
                is_up_vehicle = self.database_service._is_up_vehicle(vehicle_number)
                required_documents = self.database_service._get_required_documents(is_up_vehicle)
                
                session.is_up_vehicle = is_up_vehicle
                session.required_documents = required_documents
                session.save()
            
            # Convert validation_data to extracted_data format
            extracted_data = {
                'supplier_name': validation_data.get('supplier_name', ''),
                'receiver_name': validation_data.get('receiver_name', ''),
                'bill_no': validation_data.get('bill_no', ''),
                'bill_date': validation_data.get('bill_date', ''),
                'po_no': validation_data.get('po_no', ''),
                'quantity': validation_data.get('quantity', ''),
                'bag_count': validation_data.get('bag_count', ''),
                'hsn_code': validation_data.get('hsn_code', ''),
                'rate': validation_data.get('rate', ''),
                'value_of_supply': validation_data.get('value_of_supply', ''),
                'product_name': validation_data.get('product_name', ''),
                'vehicle_number': validation_data.get('vehicle_number', ''),
                'sender_gst': validation_data.get('sender_gst', ''),
                'receiver_gst': validation_data.get('receiver_gst', ''),
                'state': validation_data.get('state', ''),
                'nine_hour_no': validation_data.get('nine_hour_no', ''),
                'gate_pass_no': validation_data.get('gate_pass_no', ''),
                'anugya_patra_no': validation_data.get('anugya_patra_no', ''),
                'bilti_no': validation_data.get('bilti_no', ''),
                'is_up_vehicle': is_up_vehicle if vehicle_number else None,
                'required_documents': required_documents if vehicle_number else [],
                'next_steps': self._get_next_steps(is_up_vehicle) if vehicle_number else []
            }
            
            # Store document data in database
            success = self.database_service.store_document_data(
                session_id=session_id,
                document_type=DocumentType.BILL,
                extracted_data=extracted_data,
                image_path=None,  # No image for manual entry
                confidence_score=100,  # Manual entry has full confidence
                validation_data=validation_data,
                is_validated=True
            )
            
            if success:
                # Update session status
                session.documents_uploaded = [DocumentType.BILL]
                session.documents_processed = [DocumentType.BILL]
                session.status = ProcessingStatus.COMPLETED
                session.is_validated = True
                session.validated_by = request.user
                session.validated_at = timezone.now()
                session.save()
                
                # Log the activity
                OCRProcessingLog.objects.create(
                    session_id=session_id,
                    activity_type='manual_entry',
                    document_type=DocumentType.BILL,
                    status=ProcessingStatus.COMPLETED,
                    success=True
                )
                
                return Response({
                    'success': True,
                    'message': 'Manual bill entry validated successfully',
                    'data': {
                        'session_id': session_id,
                        'document_type': DocumentType.BILL,
                        'validation_data': validation_data,
                        'is_validated': True,
                        'vehicle_number': vehicle_number,
                        'is_up_vehicle': is_up_vehicle,
                        'required_documents': required_documents,
                        'next_steps': self._get_next_steps(is_up_vehicle) if vehicle_number else []
                    }
                }, status=status.HTTP_200_OK)
            else:
                return Response({
                    'success': False,
                    'error': 'Failed to save manual entry data'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                
        except Exception as e:
            return Response({
                'success': False,
                'error': f'Manual bill entry failed: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def _handle_manual_document_entry(self, request, document_type):
        """
        Handle manual document entry without file upload for any document type
        """
        try:
            # Parse validation data
            validation_data = {}
            for key, value in request.data.items():
                if key.startswith('validation_data[') and key.endswith(']'):
                    field_name = key.replace('validation_data[', '').replace(']', '')
                    validation_data[field_name] = value
                elif key == 'validation_data' and isinstance(value, dict):
                    validation_data = value
            
            # Try to get existing session first (for multi-document flow)
            temp_session_id = request.data.get('session_id', '')
            if temp_session_id.startswith('temp-') and temp_session_id in self._session_id_cache:
                # Use existing session from cache (multi-document flow)
                session_id = self._session_id_cache[temp_session_id]
                session = OCRSession.objects.get(session_id=session_id)
                vehicle_number = session.vehicle_number or validation_data.get('vehicle_number', '')
                print(f"🔍 Backend - Using existing session {session_id} for multi-document flow")
            else:
                # Create new session (first document)
                vehicle_number = validation_data.get('vehicle_number', '')
                session_id = self.database_service.create_ocr_session(vehicle_number, request.user)
                
                # Get the session that was created
                session = OCRSession.objects.get(session_id=session_id)
                print(f"🔍 Backend - Created new session {session_id} for first document")
            
            # Update session with extracted vehicle number and determine type
            if vehicle_number:
                session.vehicle_number = vehicle_number
                
                # Determine if UP vehicle and set required documents
                is_up_vehicle = self.database_service._is_up_vehicle(vehicle_number)
                required_documents = self.database_service._get_required_documents(is_up_vehicle)
                
                session.is_up_vehicle = is_up_vehicle
                session.required_documents = required_documents
                session.save()
            
            # Convert validation_data to extracted_data format based on document type
            extracted_data = self._build_extracted_data_for_document_type(validation_data, document_type)
            
            # Store document data in database
            success = self.database_service.store_document_data(
                session_id=session_id,
                document_type=document_type,
                extracted_data=extracted_data,
                image_path=None,  # No image for manual entry
                confidence_score=100,  # Manual entry has full confidence
                validation_data=validation_data,
                is_validated=True
            )
            
            if success:
                # Update session status
                session.documents_uploaded = [document_type]
                session.documents_processed = [document_type]
                session.status = ProcessingStatus.COMPLETED
                session.is_validated = True
                session.validated_by = request.user
                session.validated_at = timezone.now()
                session.save()
                
                # Log the activity
                OCRProcessingLog.objects.create(
                    session_id=session_id,
                    activity_type='manual_entry',
                    document_type=document_type,
                    status=ProcessingStatus.COMPLETED,
                    success=True
                )
                
                return Response({
                    'success': True,
                    'message': f'Manual {document_type.lower()} entry validated successfully',
                    'data': {
                        'session_id': session_id,
                        'document_type': document_type,
                        'validation_data': validation_data,
                        'is_validated': True,
                        'vehicle_number': vehicle_number,
                        'is_up_vehicle': session.is_up_vehicle,
                        'required_documents': session.required_documents,
                        'next_steps': self._get_next_steps(session.is_up_vehicle) if vehicle_number else []
                    }
                }, status=status.HTTP_200_OK)
            else:
                return Response({
                    'success': False,
                    'error': 'Failed to save manual entry data'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                
        except Exception as e:
            return Response({
                'success': False,
                'error': f'Manual {document_type.lower()} entry failed: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    # ==================== TRUCK IMAGE UPLOAD ENDPOINT ====================
    
    @action(detail=False, methods=['post'], url_path='upload/truck-image')
    def upload_truck_image(self, request):
        """
        Upload truck image for a session (no OCR processing, just image storage)
        """
        start_time = time.time()
        
        # Validate required fields
        session_id = request.data.get('session_id')
        if not session_id:
            return Response({
                'success': False,
                'error': 'Session ID is required'
            }, status=status.HTTP_400_BAD_REQUEST)
            
        if 'image' not in request.FILES:
            return Response({
                'success': False,
                'error': 'Truck image file is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        image = request.FILES['image']
        
        try:
            # Verify session exists
            session = get_object_or_404(OCRSession, session_id=session_id)
            
            # Update session status
            session.status = ProcessingStatus.PROCESSING
            session.save()
            
            # Save truck image to storage
            image_save_result = image_storage_service.save_image(session_id, 'truck', image)
            
            if not image_save_result['success']:
                return Response({
                    'success': False,
                    'error': f'Failed to save truck image: {image_save_result["error"]}'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
            # Store truck image data in database (no OCR data, just image path)
            truck_image_data = {
                'image_path': image_save_result['file_path'],
                'upload_timestamp': timezone.now().isoformat(),
                'file_size': image.size,
                'vehicle_number': session.vehicle_number or 'unknown'
            }
            
            success = self.database_service.store_document_data(
                session_id=session_id,
                document_type='TRUCK_IMAGE',  # Custom document type for truck images
                extracted_data=truck_image_data,
                image_path=image_save_result['file_path'],
                confidence_score=100  # No OCR, so full confidence in storage
            )
            
            if success:
                # Update session to completed processing
                session.status = ProcessingStatus.COMPLETED
                session.save()
                
                # Log the activity
                processing_time = time.time() - start_time
                OCRProcessingLog.objects.create(
                    session_id=session_id,
                    activity_type='truck_image_upload',
                    document_type='TRUCK_IMAGE',
                    status=ProcessingStatus.COMPLETED,
                    success=True,
                    processing_time_ms=int(processing_time * 1000)
                )
                
                return Response({
                    'success': True,
                    'message': 'Truck image uploaded successfully',
                    'data': {
                        'session_id': session_id,
                        'image_path': image_save_result['file_path'],
                        'processing_time': round(processing_time, 2),
                        'file_size': image.size,
                        'vehicle_number': session.vehicle_number
                    }
                }, status=status.HTTP_200_OK)
            else:
                return Response({
                    'success': False,
                    'error': 'Failed to store truck image data'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                
        except Exception as e:
            # Log the error
            OCRProcessingLog.objects.create(
                session_id=session_id,
                activity_type='truck_image_upload',
                document_type='TRUCK_IMAGE',
                status=ProcessingStatus.FAILED,
                success=False,
                error_message=str(e),
                processing_time_ms=int((time.time() - start_time) * 1000)
            )
            
            return Response({
                'success': False,
                'error': f'Truck image upload failed: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def _build_extracted_data_for_document_type(self, validation_data, document_type):
        """
        Build extracted data structure based on document type
        """
        if document_type == DocumentType.NINE_HOUR:
            return {
                'supplier_name': validation_data.get('supplier_name', ''),
                'receiver_name': validation_data.get('receiver_name', ''),
                'product_name': validation_data.get('product_name', ''),
                'rate': validation_data.get('rate', ''),
                'total_amount': validation_data.get('total_amount', ''),
                'weight': validation_data.get('weight', ''),
                'nine_hour_no': validation_data.get('nine_hour_no', '')
            }
        elif document_type == DocumentType.GATE_PASS:
            return {
                'supplier_name': validation_data.get('supplier_name', ''),
                'receiver_name': validation_data.get('receiver_name', ''),
                'weight': validation_data.get('weight', ''),
                'product_name': validation_data.get('product_name', ''),
                'gate_pass_no': validation_data.get('gate_pass_no', '')
            }
        elif document_type == DocumentType.ANUYOG_PATRA:
            return {
                'anugya_patra_no': validation_data.get('anugya_patra_no', ''),
                'product_name': validation_data.get('product_name', ''),
                'total_weight': validation_data.get('total_weight', ''),
                'supplier_name': validation_data.get('supplier_name', ''),
                'receiver_name': validation_data.get('receiver_name', ''),
                'date_issued': validation_data.get('date_issued', '')
            }
        else:
            # Fallback for any other document types
            return validation_data