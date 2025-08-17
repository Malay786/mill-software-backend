import json
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from decimal import Decimal
from django.core.cache import caches
from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()

class OCRDataStatus:
    """Status constants for OCR data processing"""
    UPLOADED = 'UPLOADED'
    PROCESSING = 'PROCESSING'
    COMPLETED = 'COMPLETED'
    FAILED = 'FAILED'
    VALIDATED = 'VALIDATED'
    READY_FOR_WEIGHT_BRIDGE = 'READY_FOR_WEIGHT_BRIDGE'

class DocumentType:
    """Document type constants"""
    BILL = 'BILL'
    NINE_HOUR = 'NINE_HOUR'
    GATE_PASS = 'GATE_PASS'
    ANUYOG_PATRA = 'ANUYOG_PATRA'

class OCRRedisService:
    """Service for managing OCR data in Redis cache"""
    
    def __init__(self):
        self.cache = caches['ocr_data']
        self.timeout = settings.OCR_CACHE_TIMEOUT
    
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
    
    def _get_session_key(self, session_id: str) -> str:
        """Generate Redis key for OCR session"""
        return f"ocr_session:{session_id}"
    
    def _get_document_key(self, session_id: str, document_type: str) -> str:
        """Generate Redis key for specific document in session"""
        return f"ocr_session:{session_id}:doc:{document_type}"
    
    def _get_validation_key(self, session_id: str) -> str:
        """Generate Redis key for validation results"""
        return f"ocr_session:{session_id}:validation"
    
    def create_ocr_session(self, vehicle_number: str, uploaded_by: User) -> str:
        """Create a new OCR processing session"""
        session_id = str(uuid.uuid4())
        print(f"DEBUG: create_ocr_session - Generated session_id: {session_id}")
        print(f"DEBUG: create_ocr_session - vehicle_number: {vehicle_number}")
        print(f"DEBUG: create_ocr_session - uploaded_by: {uploaded_by.user_id}")
        
        session_data = {
            'session_id': session_id,
            'vehicle_number': vehicle_number,
            'uploaded_by': str(uploaded_by.user_id),  # Convert UUID to string
            'created_at': datetime.now().isoformat(),
            'status': OCRDataStatus.UPLOADED,
            'documents': {},
            'validation_results': None,
            'weight_bridge_ready': False
        }
        
        session_key = self._get_session_key(session_id)
        print(f"DEBUG: create_ocr_session - Storing session with key: {session_key}")
        
        self.cache.set(
            session_key,
            json.dumps(session_data),
            self.timeout
        )
        
        print(f"DEBUG: create_ocr_session - Session stored successfully")
        return session_id
    
    def store_document_data(self, session_id: str, document_type: str, 
                           extracted_data: Dict[str, Any], 
                           image_path: str = None,
                           confidence_score: float = None,
                           validation_data: Dict[str, Any] = None,
                           is_validated: bool = False) -> bool:
        """Store extracted OCR data for a specific document type"""
        try:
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
            
            # Store document data
            self.cache.set(
                self._get_document_key(session_id, document_type),
                json.dumps(document_data),
                self.timeout
            )
            
            # Update session with document info
            session_key = self._get_session_key(session_id)
            session_data = self.cache.get(session_key)
            if session_data:
                session = json.loads(session_data)
                session['documents'][document_type] = {
                    'status': OCRDataStatus.COMPLETED,
                    'processed_at': datetime.now().isoformat()
                }
                self.cache.set(session_key, json.dumps(session), self.timeout)
            
            return True
        except Exception as e:
            print(f"Error storing document data: {e}")
            return False
    
    def get_session_data(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get complete session data"""
        try:
            print(f"DEBUG: get_session_data called with session_id: {session_id}")
            
            session_key = self._get_session_key(session_id)
            print(f"DEBUG: Looking for session with key: {session_key}")
            
            session_data = self.cache.get(session_key)
            if not session_data:
                print(f"DEBUG: No session data found for key: {session_key}")
                return None
            
            print(f"DEBUG: Session data found, parsing JSON...")
            session = json.loads(session_data)
            print(f"DEBUG: Session data: {session}")
            
            # Determine required documents based on vehicle type
            vehicle_number = session.get('vehicle_number', '')
            is_up_vehicle = session.get('is_up_vehicle', False)
            
            # If is_up_vehicle is not set, determine it from vehicle number
            if not is_up_vehicle and vehicle_number:
                is_up_vehicle = vehicle_number.upper().startswith('UP') or 'UP' in vehicle_number.upper()
            
            # Get required documents based on vehicle type
            if is_up_vehicle:
                required_documents = [DocumentType.BILL, DocumentType.NINE_HOUR, DocumentType.GATE_PASS]
                print(f"DEBUG: UP vehicle - looking for required documents: {required_documents}")
            else:
                required_documents = [DocumentType.BILL, DocumentType.ANUYOG_PATRA]
                print(f"DEBUG: Non-UP vehicle - looking for required documents: {required_documents}")
            
            # Get document data for required documents only
            documents = {}
            for doc_type in required_documents:
                doc_key = self._get_document_key(session_id, doc_type)
                print(f"DEBUG: Looking for document {doc_type} with key: {doc_key}")
                
                doc_data = self.cache.get(doc_key)
                if doc_data:
                    print(f"DEBUG: Found document data for {doc_type}")
                    documents[doc_type] = json.loads(doc_data)
                else:
                    print(f"DEBUG: No document data found for {doc_type}")
            
            print(f"DEBUG: Found documents: {list(documents.keys())}")
            session['documents_data'] = documents
            
            # Get validation results if available
            validation_key = self._get_validation_key(session_id)
            validation_data = self.cache.get(validation_key)
            if validation_data:
                print(f"DEBUG: Found validation data")
                session['validation_results'] = json.loads(validation_data)
            else:
                print(f"DEBUG: No validation data found")
            
            print(f"DEBUG: Final session data keys: {list(session.keys())}")
            return session
            
        except Exception as e:
            print(f"DEBUG: Error in get_session_data: {e}")
            return None
    
    def get_document_data(self, session_id: str, document_type: str) -> Optional[Dict[str, Any]]:
        """Get data for a specific document type"""
        try:
            doc_data = self.cache.get(self._get_document_key(session_id, document_type))
            return json.loads(doc_data) if doc_data else None
        except Exception as e:
            print(f"Error getting document data: {e}")
            return None
    
    def update_session_status(self, session_id: str, status: str) -> bool:
        """Update the status of an OCR session"""
        try:
            session_key = self._get_session_key(session_id)
            session_data = self.cache.get(session_key)
            if session_data:
                session = json.loads(session_data)
                session['status'] = status
                session['updated_at'] = datetime.now().isoformat()
                self.cache.set(session_key, json.dumps(session), self.timeout)
                return True
            return False
        except Exception as e:
            print(f"Error updating session status: {e}")
            return False
    
    def store_validation_results(self, session_id: str, validation_data: Dict[str, Any]) -> bool:
        """Store validation results for a session"""
        try:
            # Convert validation_data to be JSON serializable
            serializable_data = self._convert_decimals_to_float(validation_data)
            serializable_data['validated_at'] = datetime.now().isoformat()
            
            self.cache.set(
                self._get_validation_key(session_id),
                json.dumps(serializable_data),
                self.timeout
            )
            
            # Don't update session status here - let mark_ready_for_weight_bridge handle it
            return True
        except Exception as e:
            print(f"Error storing validation results: {e}")
            return False
    
    def mark_ready_for_weight_bridge(self, session_id: str, weight_bridge_data: Dict[str, Any]) -> bool:
        """Mark session as ready for weight bridge entry"""
        try:
            print(f"DEBUG: mark_ready_for_weight_bridge called for session {session_id}")
            session_key = self._get_session_key(session_id)
            print(f"DEBUG: Session key: {session_key}")
            
            session_data = self.cache.get(session_key)
            print(f"DEBUG: Session data found: {session_data is not None}")
            
            if session_data:
                session = json.loads(session_data)
                print(f"DEBUG: Current session status: {session.get('status')}")
                
                session['status'] = OCRDataStatus.READY_FOR_WEIGHT_BRIDGE
                # Convert Decimal objects to float before storing
                session['weight_bridge_data'] = self._convert_decimals_to_float(weight_bridge_data)
                session['ready_at'] = datetime.now().isoformat()
                session['weight_bridge_ready'] = True
                
                print(f"DEBUG: Updated session status to: {session['status']}")
                
                result = self.cache.set(session_key, json.dumps(session), self.timeout)
                print(f"DEBUG: Cache set result: {result}")
                return True
            else:
                print(f"DEBUG: No session data found for key: {session_key}")
                return False
        except Exception as e:
            print(f"Error marking ready for weight bridge: {e}")
            return False
    
    def get_sessions_by_vehicle(self, vehicle_number: str) -> List[Dict[str, Any]]:
        """Get all sessions for a specific vehicle number"""
        # This is a simplified implementation - in production you might want to maintain an index
        sessions = []
        # Note: This would need a more sophisticated approach in production
        # For now, we'll rely on the application to track sessions by vehicle
        return sessions
    
    def delete_session(self, session_id: str) -> bool:
        """Delete a session and all its associated data"""
        try:
            # Delete session data
            self.cache.delete(self._get_session_key(session_id))
            
            # Delete all document data
            for doc_type in [DocumentType.BILL, DocumentType.NINE_HOUR, 
                           DocumentType.GATE_PASS, DocumentType.ANUYOG_PATRA]:
                self.cache.delete(self._get_document_key(session_id, doc_type))
            
            # Delete validation data
            self.cache.delete(self._get_validation_key(session_id))
            
            return True
        except Exception as e:
            print(f"Error deleting session: {e}")
            return False
    
    def cleanup_expired_sessions(self) -> int:
        """Clean up expired sessions (Redis handles this automatically with TTL)"""
        # Redis automatically handles expiration based on TTL
        # This method could be used for additional cleanup if needed
        return 0
    
    def get_session_count(self) -> int:
        """Get total number of active sessions (approximate)"""
        # This is a simplified implementation
        # In production, you might want to maintain a separate counter
        return 0 

    def update_session_vehicle_number(self, session_id: str, vehicle_number: str) -> bool:
        """
        Update vehicle number in existing session
        """
        try:
            session_key = self._get_session_key(session_id)
            session_data = self.cache.get(session_key)
            
            if session_data:
                # Update vehicle number
                session_data = json.loads(session_data)
                session_data['vehicle_number'] = vehicle_number
                session_data['updated_at'] = datetime.now().isoformat()
                
                # Determine if UP vehicle and set required documents
                from .validation_service import OCRValidationService
                validation_service = OCRValidationService()
                is_up_vehicle = validation_service._is_up_vehicle(vehicle_number)
                required_documents = validation_service._get_required_documents(is_up_vehicle)
                
                # Add vehicle type information to session
                session_data['is_up_vehicle'] = is_up_vehicle
                session_data['required_documents'] = required_documents
                
                # Save updated session data
                self.cache.set(session_key, json.dumps(session_data), self.timeout)
                
                print(f"🔍 Backend - Updated session with vehicle info: {vehicle_number}, is_up_vehicle: {is_up_vehicle}")
                
                return True
            else:
                return False
                
        except Exception as e:
            print(f"Error updating session vehicle number: {e}")
            return False 