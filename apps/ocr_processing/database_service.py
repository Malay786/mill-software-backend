import uuid
from datetime import datetime
from typing import Dict, List, Optional, Any
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.db import transaction

from .models import OCRSession, ProcessingStatus, DocumentType

User = get_user_model()

class OCRDataStatus:
    """Status constants for OCR data processing"""
    UPLOADED = 'UPLOADED'
    PROCESSING = 'PROCESSING'
    COMPLETED = 'COMPLETED'
    FAILED = 'FAILED'
    VALIDATED = 'VALIDATED'
    READY_FOR_WEIGHT_BRIDGE = 'READY_FOR_WEIGHT_BRIDGE'

class OCRDatabaseService:
    """Service for managing OCR data in database (replaces Redis service)"""
    
    def _convert_decimals_to_float(self, obj):
        """Convert Decimal and UUID objects to JSON serializable types"""
        if isinstance(obj, Decimal):
            return float(obj)
        elif hasattr(obj, 'hex'):  # UUID objects have hex method
            return str(obj)
        elif isinstance(obj, dict):
            return {key: self._convert_decimals_to_float(value) for key, value in obj.items()}
        elif isinstance(obj, list):
            return [self._convert_decimals_to_float(item) for item in obj]
        else:
            return obj
    
    def create_ocr_session(self, vehicle_number: str, uploaded_by: User) -> str:
        """Create a new OCR processing session"""
        session_id = str(uuid.uuid4())
        print(f"DEBUG: create_ocr_session - Generated session_id: {session_id}")
        print(f"DEBUG: create_ocr_session - vehicle_number: {vehicle_number}")
        print(f"DEBUG: create_ocr_session - uploaded_by: {uploaded_by.user_id}")
        
        session_data = {
            'session_id': session_id,
            'vehicle_number': vehicle_number,
            'uploaded_by': str(uploaded_by.user_id),
            'created_at': datetime.now().isoformat(),
            'status': OCRDataStatus.UPLOADED,
            'documents': {},
            'validation_results': None,
            'weight_bridge_ready': False
        }
        
        # Create session in database
        with transaction.atomic():
            session = OCRSession.objects.create(
                session_id=session_id,
                vehicle_number=vehicle_number,
                uploaded_by=uploaded_by,
                status=ProcessingStatus.UPLOADED,
                session_data=session_data,
                documents_data={}
            )
        
        print(f"DEBUG: create_ocr_session - Session stored successfully in database")
        return session_id
    
    def store_document_data(self, session_id: str, document_type: str, 
                           extracted_data: Dict[str, Any], 
                           image_path: str = None,
                           confidence_score: float = None,
                           validation_data: Dict[str, Any] = None,
                           is_validated: bool = False) -> bool:
        """Store extracted OCR data for a specific document type"""
        try:
            print(f"DEBUG: Storing document data for session {session_id}, document type: {document_type}")
            with transaction.atomic():
                session = OCRSession.objects.select_for_update().get(session_id=session_id)
                
                document_data = {
                    'document_type': document_type,
                    'extracted_data': extracted_data,
                    'image_path': image_path,
                    'confidence_score': confidence_score,
                    'processed_at': datetime.now().isoformat(),
                    'status': OCRDataStatus.COMPLETED
                }
                
                # Add validation data if provided
                if validation_data is not None:
                    document_data['validation_data'] = validation_data
                    document_data['is_validated'] = is_validated
                
                # Update documents_data - need to create new dict for JSONField to detect change
                documents_data = session.documents_data or {}
                documents_data[document_type] = document_data
                session.documents_data = documents_data
                print(f"DEBUG: Stored document {document_type} in session. All documents: {list(documents_data.keys())}")
                
                # Update session_data documents info - need to create new dict for JSONField to detect change
                session_data = session.session_data or {}
                if 'documents' not in session_data:
                    session_data['documents'] = {}
                session_data['documents'][document_type] = {
                    'status': OCRDataStatus.COMPLETED,
                    'processed_at': datetime.now().isoformat()
                }
                session.session_data = session_data
                
                session.save()
                
                # Verify the save worked
                session.refresh_from_db()
                print(f"DEBUG: After save, documents_data contains: {list(session.documents_data.keys()) if session.documents_data else 'None'}")
            
            return True
        except Exception as e:
            print(f"Error storing document data: {e}")
            return False
    
    def get_session_data(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get complete session data"""
        try:
            print(f"DEBUG: get_session_data called with session_id: {session_id}")
            
            session = OCRSession.objects.filter(session_id=session_id).first()
            if not session:
                print(f"DEBUG: No session found with id: {session_id}")
                return None
            
            print(f"DEBUG: Session found in database")
            
            # Build session data from database
            session_data = session.session_data or {}
            
            # Update with current values from model
            session_data['session_id'] = str(session.session_id)
            session_data['vehicle_number'] = session.vehicle_number
            session_data['uploaded_by'] = str(session.uploaded_by.user_id)
            session_data['status'] = session.status
            session_data['is_up_vehicle'] = session.is_up_vehicle
            session_data['required_documents'] = session.required_documents
            
            # Determine required documents based on vehicle type
            vehicle_number = session.vehicle_number or ''
            is_up_vehicle = session.is_up_vehicle
            
            # If is_up_vehicle is not set, determine it from vehicle number
            if is_up_vehicle is None and vehicle_number:
                is_up_vehicle = vehicle_number.upper().startswith('UP') or 'UP' in vehicle_number.upper()
                session_data['is_up_vehicle'] = is_up_vehicle
            
            # Get required documents based on vehicle type
            if is_up_vehicle:
                required_documents = [DocumentType.BILL, DocumentType.NINE_HOUR, DocumentType.GATE_PASS]
                print(f"DEBUG: UP vehicle - required documents: {required_documents}")
            else:
                required_documents = [DocumentType.BILL, DocumentType.ANUYOG_PATRA]
                print(f"DEBUG: Non-UP vehicle - required documents: {required_documents}")
            
            # Get document data for required documents only
            documents = {}
            if session.documents_data:
                for doc_type in required_documents:
                    if doc_type in session.documents_data:
                        print(f"DEBUG: Found document data for {doc_type}")
                        documents[doc_type] = session.documents_data[doc_type]
                    else:
                        print(f"DEBUG: No document data found for {doc_type}")
            
            print(f"DEBUG: Found documents: {list(documents.keys())}")
            session_data['documents_data'] = documents
            
            # Get validation results if available
            if session.validation_results:
                print(f"DEBUG: Found validation data")
                session_data['validation_results'] = session.validation_results
            else:
                print(f"DEBUG: No validation data found")
            
            # Add weight bridge data if available
            if session.weight_bridge_data:
                session_data['weight_bridge_data'] = session.weight_bridge_data
                session_data['weight_bridge_ready'] = session.weight_bridge_ready
            
            print(f"DEBUG: Final session data keys: {list(session_data.keys())}")
            return session_data
            
        except Exception as e:
            print(f"DEBUG: Error in get_session_data: {e}")
            return None
    
    def get_document_data(self, session_id: str, document_type: str) -> Optional[Dict[str, Any]]:
        """Get data for a specific document type"""
        try:
            print(f"DEBUG: Getting document data for session {session_id}, document type: {document_type}")
            session = OCRSession.objects.filter(session_id=session_id).first()
            if session:
                print(f"DEBUG: Session found. Documents data exists: {session.documents_data is not None}")
                if session.documents_data:
                    print(f"DEBUG: Available documents: {list(session.documents_data.keys())}")
                    doc_data = session.documents_data.get(document_type)
                    if doc_data:
                        print(f"DEBUG: Document {document_type} found")
                        return doc_data
                    else:
                        print(f"DEBUG: Document {document_type} NOT found in available documents")
                
                # Check if document was processed but data not stored (legacy sessions)
                if document_type in session.documents_processed:
                    print(f"DEBUG: Document {document_type} was processed but data not stored. Creating placeholder data.")
                    # Return placeholder data structure for legacy sessions
                    return {
                        'document_type': document_type,
                        'extracted_data': {},
                        'status': 'COMPLETED',
                        'legacy_session': True,
                        'message': 'Document was processed in legacy system. Please re-upload document to get validation data.'
                    }
            else:
                print(f"DEBUG: Session not found")
            return None
        except Exception as e:
            print(f"Error getting document data: {e}")
            return None
    
    def update_session_status(self, session_id: str, status: str) -> bool:
        """Update the status of an OCR session"""
        try:
            with transaction.atomic():
                session = OCRSession.objects.select_for_update().get(session_id=session_id)
                session.status = status
                
                # Update session_data as well
                if session.session_data is None:
                    session.session_data = {}
                session.session_data['status'] = status
                session.session_data['updated_at'] = datetime.now().isoformat()
                
                session.save()
                return True
        except Exception as e:
            print(f"Error updating session status: {e}")
            return False
    
    def store_validation_results(self, session_id: str, validation_data: Dict[str, Any]) -> bool:
        """Store validation results for a session"""
        try:
            with transaction.atomic():
                session = OCRSession.objects.select_for_update().get(session_id=session_id)
                
                # Convert validation_data to be JSON serializable
                serializable_data = self._convert_decimals_to_float(validation_data)
                serializable_data['validated_at'] = datetime.now().isoformat()
                
                session.validation_results = serializable_data
                session.is_validated = True
                session.validated_at = timezone.now()
                
                # Update validated_by if present in validation data
                if 'validated_by' in validation_data:
                    try:
                        validated_by_id = validation_data['validated_by']
                        if hasattr(validated_by_id, 'hex'):  # UUID object
                            validated_by_id = str(validated_by_id)
                        session.validated_by = User.objects.get(user_id=validated_by_id)
                    except User.DoesNotExist:
                        pass
                
                session.save()
                return True
        except Exception as e:
            print(f"Error storing validation results: {e}")
            return False
    
    def mark_ready_for_weight_bridge(self, session_id: str, weight_bridge_data: Dict[str, Any]) -> bool:
        """Mark session as ready for weight bridge entry"""
        try:
            print(f"DEBUG: mark_ready_for_weight_bridge called for session {session_id}")
            
            with transaction.atomic():
                session = OCRSession.objects.select_for_update().get(session_id=session_id)
                print(f"DEBUG: Current session status: {session.status}")
                
                session.status = ProcessingStatus.READY_FOR_WEIGHT_BRIDGE
                # Convert Decimal objects to float before storing
                session.weight_bridge_data = self._convert_decimals_to_float(weight_bridge_data)
                session.weight_bridge_ready = True
                
                # Update session_data as well
                if session.session_data is None:
                    session.session_data = {}
                session.session_data['status'] = OCRDataStatus.READY_FOR_WEIGHT_BRIDGE
                session.session_data['weight_bridge_data'] = session.weight_bridge_data
                session.session_data['ready_at'] = datetime.now().isoformat()
                session.session_data['weight_bridge_ready'] = True
                
                print(f"DEBUG: Updated session status to: {session.status}")
                
                session.save()
                print(f"DEBUG: Session saved successfully")
                return True
        except Exception as e:
            print(f"Error marking ready for weight bridge: {e}")
            return False
    
    def get_sessions_by_vehicle(self, vehicle_number: str) -> List[Dict[str, Any]]:
        """Get all sessions for a specific vehicle number"""
        sessions = []
        try:
            db_sessions = OCRSession.objects.filter(vehicle_number=vehicle_number).order_by('-created_at')
            for session in db_sessions:
                sessions.append({
                    'session_id': str(session.session_id),
                    'vehicle_number': session.vehicle_number,
                    'status': session.status,
                    'created_at': session.created_at.isoformat(),
                    'uploaded_by': str(session.uploaded_by.user_id)
                })
        except Exception as e:
            print(f"Error getting sessions by vehicle: {e}")
        return sessions
    
    def delete_session(self, session_id: str) -> bool:
        """Delete a session and all its associated data"""
        try:
            OCRSession.objects.filter(session_id=session_id).delete()
            return True
        except Exception as e:
            print(f"Error deleting session: {e}")
            return False
    
    def cleanup_expired_sessions(self, hours: int = 24) -> int:
        """Clean up sessions older than specified hours"""
        try:
            from datetime import timedelta
            cutoff_date = timezone.now() - timedelta(hours=hours)
            deleted_count, _ = OCRSession.objects.filter(
                created_at__lt=cutoff_date,
                weight_bridge_entry_created=False
            ).delete()
            return deleted_count
        except Exception as e:
            print(f"Error cleaning up sessions: {e}")
            return 0
    
    def get_session_count(self) -> int:
        """Get total number of active sessions"""
        try:
            return OCRSession.objects.filter(
                status__in=[
                    ProcessingStatus.UPLOADED,
                    ProcessingStatus.PROCESSING,
                    ProcessingStatus.COMPLETED,
                    ProcessingStatus.VALIDATED,
                    ProcessingStatus.READY_FOR_WEIGHT_BRIDGE
                ]
            ).count()
        except Exception as e:
            print(f"Error getting session count: {e}")
            return 0 

    def update_session_vehicle_number(self, session_id: str, vehicle_number: str) -> bool:
        """
        Update vehicle number in existing session
        """
        try:
            with transaction.atomic():
                session = OCRSession.objects.select_for_update().get(session_id=session_id)
                
                # Update vehicle number
                session.vehicle_number = vehicle_number
                
                # Determine if UP vehicle and set required documents
                is_up_vehicle = self._is_up_vehicle(vehicle_number)
                required_documents = self._get_required_documents(is_up_vehicle)
                
                # Update session fields
                session.is_up_vehicle = is_up_vehicle
                session.required_documents = required_documents
                
                # Update session_data
                if session.session_data is None:
                    session.session_data = {}
                session.session_data['vehicle_number'] = vehicle_number
                session.session_data['is_up_vehicle'] = is_up_vehicle
                session.session_data['required_documents'] = required_documents
                session.session_data['updated_at'] = datetime.now().isoformat()
                
                session.save()
                
                print(f"🔍 Backend - Updated session with vehicle info: {vehicle_number}, is_up_vehicle: {is_up_vehicle}")
                
                return True
        except Exception as e:
            print(f"Error updating session vehicle number: {e}")
            return False
    
    def _is_up_vehicle(self, vehicle_number: str) -> bool:
        """Determine if vehicle is from UP based on vehicle number"""
        if not vehicle_number:
            return False
        return vehicle_number.upper().startswith('UP')
    
    def _get_required_documents(self, is_up_vehicle: bool) -> List[str]:
        """Get list of required documents based on vehicle type"""
        if is_up_vehicle:
            # UP vehicles need: Bill, 9-Hour, Gate Pass
            return [DocumentType.BILL, DocumentType.NINE_HOUR, DocumentType.GATE_PASS]
        else:
            # Non-UP vehicles need: Bill, Anuyog Patra
            return [DocumentType.BILL, DocumentType.ANUYOG_PATRA]