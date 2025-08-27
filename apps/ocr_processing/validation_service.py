import json
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.utils import timezone
from apps.suppliers.models import Supplier
from apps.weight_bridge.models import WeightBridgeEntry
from .database_service import OCRDatabaseService, DocumentType, OCRDataStatus

User = get_user_model()

class OCRValidationService:
    """Service for validating OCR data and preparing weight bridge entries"""
    
    def __init__(self):
        self.database_service = OCRDatabaseService()
    
    def validate_session(self, session_id: str, validated_by: User) -> Dict[str, Any]:
        """Validate a complete OCR session and prepare for weight bridge"""
        try:
            print(f"DEBUG: Starting validation for session {session_id}")
            
            # Get session data
            session_data = self.database_service.get_session_data(session_id)
            if not session_data:
                print(f"DEBUG: Session data not found for {session_id}")
                return {
                    'success': False,
                    'error': 'Session not found'
                }
            
            print(f"DEBUG: Session data retrieved, vehicle: {session_data.get('vehicle_number')}")
            
            # Check if all required documents are present
            validation_result = self._validate_required_documents(session_data)
            if not validation_result['success']:
                print(f"DEBUG: Required documents validation failed: {validation_result['error']}")
                return validation_result
            
            print(f"DEBUG: Required documents validation passed")
            
            # Extract and validate data from documents
            extracted_data = self._extract_and_validate_data(session_data)
            if not extracted_data['success']:
                print(f"DEBUG: Data extraction failed: {extracted_data['error']}")
                return extracted_data
            
            print(f"DEBUG: Data extraction passed")
            
            # Prepare weight bridge data
            weight_bridge_data = self._prepare_weight_bridge_data(
                session_data, 
                extracted_data['data']
            )
            
            # Store validation results
            validation_results = {
                'validated_by': validated_by.user_id,
                'validated_at': datetime.now().isoformat(),
                'validation_status': 'SUCCESS',
                'extracted_data': extracted_data['data'],
                'weight_bridge_data': weight_bridge_data,
                'validation_errors': [],
                'warnings': extracted_data.get('warnings', [])
            }
            
            self.database_service.store_validation_results(session_id, validation_results)
            
            # Mark as ready for weight bridge
            print(f"DEBUG: Marking session {session_id} as ready for weight bridge")
            success = self.database_service.mark_ready_for_weight_bridge(session_id, weight_bridge_data)
            print(f"DEBUG: mark_ready_for_weight_bridge result: {success}")
            
            return {
                'success': True,
                'validation_results': validation_results,
                'weight_bridge_data': weight_bridge_data
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Validation failed: {str(e)}'
            }
    
    def _validate_required_documents(self, session_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate that all required documents are present based on vehicle state"""
        documents = session_data.get('documents_data', {})
        vehicle_number = session_data.get('vehicle_number', '')
        
        # Determine if vehicle is from UP or non-UP based on vehicle number
        is_up_vehicle = self._is_up_vehicle(vehicle_number)
        
        required_documents = self._get_required_documents(is_up_vehicle)
        
        missing_documents = []
        for doc_type in required_documents:
            if doc_type not in documents:
                missing_documents.append(doc_type)
        
        if missing_documents:
            return {
                'success': False,
                'error': f'Missing required documents: {", ".join(missing_documents)}',
                'missing_documents': missing_documents
            }
        
        return {
            'success': True,
            'is_up_vehicle': is_up_vehicle,
            'required_documents': required_documents
        }
    
    def _is_up_vehicle(self, vehicle_number: str) -> bool:
        """Determine if vehicle is from UP based on vehicle number"""
        if not vehicle_number:
            return False
        
        # Check if vehicle number starts with UP (case insensitive)
        return vehicle_number.upper().startswith('UP')
    
    def _get_required_documents(self, is_up_vehicle: bool) -> List[str]:
        """Get list of required documents based on vehicle type"""
        if is_up_vehicle:
            # UP vehicles need: Bill, 9-Hour, Gate Pass
            return [DocumentType.BILL, DocumentType.NINE_HOUR, DocumentType.GATE_PASS]
        else:
            # Non-UP vehicles need: Bill, Anuyog Patra
            return [DocumentType.BILL, DocumentType.ANUYOG_PATRA]
    
    def _extract_and_validate_data(self, session_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract and validate data from all documents"""
        documents = session_data.get('documents_data', {})
        validation_result = self._validate_required_documents(session_data)
        
        if not validation_result['success']:
            return validation_result
        
        is_up_vehicle = validation_result['is_up_vehicle']
        extracted_data = {}
        warnings = []
        
        # Extract data from Bill (always required)
        bill_data = documents.get(DocumentType.BILL, {})
        if bill_data:
            bill_extracted = bill_data.get('extracted_data', {})
            extracted_data['supplier_name'] = bill_extracted.get('supplier_name', '')
            extracted_data['receiver_name'] = bill_extracted.get('receiver_name', '')
            extracted_data['bill_no'] = bill_extracted.get('bill_no', '')
            extracted_data['po_no'] = bill_extracted.get('po_no', '')
            extracted_data['product_name'] = bill_extracted.get('product_name', '')
            extracted_data['vehicle_number'] = bill_extracted.get('vehicle_number', '')
            extracted_data['rate'] = self._parse_decimal(bill_extracted.get('rate', 0))
            extracted_data['quantity'] = self._parse_decimal(bill_extracted.get('quantity', 0))
            extracted_data['bag_count'] = bill_extracted.get('bag_count', 0)
            extracted_data['value_of_supply'] = self._parse_decimal(bill_extracted.get('value_of_supply', 0))
            extracted_data['hsn_code'] = bill_extracted.get('hsn_code', '')
            extracted_data['sender_gst'] = bill_extracted.get('sender_gst_number', '')
            extracted_data['receiver_gst'] = bill_extracted.get('receiver_gst_number', '')
            extracted_data['state'] = bill_extracted.get('state', '')
            extracted_data['nine_hour_no'] = bill_extracted.get('nine_hour_no', '')
            extracted_data['gate_pass_no'] = bill_extracted.get('gate_pass_no', '')
            extracted_data['anugya_patra_no'] = bill_extracted.get('anugya_patra_no', '')
        
        if is_up_vehicle:
            # Extract data from 9-Hour form
            nine_hour_data = documents.get(DocumentType.NINE_HOUR, {})
            if nine_hour_data:
                nine_hour_extracted = nine_hour_data.get('extracted_data', {})
                extracted_data['nine_hour_weight'] = self._parse_decimal(nine_hour_extracted.get('weight', 0))
                extracted_data['nine_hour_rate'] = self._parse_decimal(nine_hour_extracted.get('rate', 0))
                extracted_data['nine_hour_total'] = self._parse_decimal(nine_hour_extracted.get('total_amount', 0))
                extracted_data['nine_hour_no'] = nine_hour_extracted.get('nine_hour_no', '')
            
            # Extract data from Gate Pass
            gate_pass_data = documents.get(DocumentType.GATE_PASS, {})
            if gate_pass_data:
                gate_pass_extracted = gate_pass_data.get('extracted_data', {})
                extracted_data['gate_pass_weight'] = self._parse_decimal(gate_pass_extracted.get('weight', 0))
                extracted_data['gate_pass_rate'] = self._parse_decimal(gate_pass_extracted.get('rate', 0))
                extracted_data['gate_pass_total'] = self._parse_decimal(gate_pass_extracted.get('total_amount', 0))
                extracted_data['gate_pass_no'] = gate_pass_extracted.get('gate_pass_no', '')
        else:
            # Extract data from Anuyog Patra
            anuyog_data = documents.get(DocumentType.ANUYOG_PATRA, {})
            if anuyog_data:
                anuyog_extracted = anuyog_data.get('extracted_data', {})
                extracted_data['anugya_patra_no'] = anuyog_extracted.get('anugya_patra_no', '')
                extracted_data['anugya_product_name'] = anuyog_extracted.get('product_name', '')
                extracted_data['anugya_total_weight'] = anuyog_extracted.get('total_weight', '')
                extracted_data['anugya_date'] = anuyog_extracted.get('date_issued', '')
        
        # Validate data consistency
        validation_errors = self._validate_data_consistency(extracted_data, is_up_vehicle)
        if validation_errors:
            return {
                'success': False,
                'error': 'Data validation failed',
                'validation_errors': validation_errors
            }
        
        # Add is_up_vehicle flag to extracted data
        extracted_data['is_up_vehicle'] = is_up_vehicle
        
        return {
            'success': True,
            'data': extracted_data,
            'warnings': warnings,
            'is_up_vehicle': is_up_vehicle
        }
    
    def _parse_decimal(self, value) -> Decimal:
        """Safely parse decimal values"""
        try:
            if isinstance(value, (int, float)):
                return Decimal(str(value))
            elif isinstance(value, str):
                return Decimal(value.replace(',', ''))
            else:
                return Decimal('0')
        except:
            return Decimal('0')
    
    def _validate_data_consistency(self, data: Dict[str, Any], is_up_vehicle: bool) -> List[str]:
        """Validate consistency between different documents"""
        errors = []
        
        # Basic validations
        if not data.get('supplier_name'):
            errors.append('Supplier name is missing')
        
        if not data.get('vehicle_number'):
            errors.append('Vehicle number is missing')
        
        if is_up_vehicle:
            # Validate UP vehicle data
            if not data.get('nine_hour_weight') and not data.get('nine_hour_rate'):
                errors.append('9-Hour form data is incomplete')
            
            if not data.get('gate_pass_weight') and not data.get('gate_pass_rate'):
                errors.append('Gate Pass data is incomplete')
            
            # Check weight consistency between documents
            bill_weight = data.get('quantity', 0)  # Bill uses 'quantity'
            nine_hour_weight = data.get('nine_hour_weight', 0)  # 9R uses 'weight'
            gate_pass_weight = data.get('gate_pass_weight', 0)  # Gate pass uses 'weight'
            
            if bill_weight and nine_hour_weight and abs(bill_weight - nine_hour_weight) > 0.1:
                errors.append('Weight mismatch between Bill and 9-Hour form')
            
            if bill_weight and gate_pass_weight and abs(bill_weight - gate_pass_weight) > 0.1:
                errors.append('Weight mismatch between Bill and Gate Pass')
            
            # Check total amount consistency between documents
            bill_total = data.get('value_of_supply', 0)  # Bill uses 'value_of_supply'
            nine_hour_total = data.get('nine_hour_total', 0)  # 9R uses 'total_amount'
            gate_pass_total = data.get('gate_pass_total', 0)  # Gate pass uses 'total_amount'
            
            if bill_total and nine_hour_total and abs(bill_total - nine_hour_total) > 0.1:
                errors.append('Total amount mismatch between Bill and 9-Hour form')
            
            if bill_total and gate_pass_total and abs(bill_total - gate_pass_total) > 0.1:
                errors.append('Total amount mismatch between Bill and Gate Pass')
        
        return errors
    
    def _prepare_weight_bridge_data(self, session_data: Dict[str, Any], 
                                  extracted_data: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare data for weight bridge entry"""
        # Try to get supplier_id from supplier table based on supplier_name
        supplier_id = None
        supplier_name = extracted_data.get('supplier_name', '')
        if supplier_name:
            try:
                supplier = Supplier.objects.get(name__iexact=supplier_name)
                supplier_id = str(supplier.supplier_id)
            except Supplier.DoesNotExist:
                # If supplier not found, we'll handle this in create_weight_bridge_entry
                pass
        
        # Handle quantity/weight mapping - bill uses 'quantity', others use 'weight'
        quantity_or_weight = extracted_data.get('quantity') or extracted_data.get('weight', 0)
        
        # Handle total amount mapping - bill uses 'value_of_supply', others use 'total_amount'
        total_amount = extracted_data.get('value_of_supply') or extracted_data.get('total_amount', 0)
        
        weight_bridge_data = {
            'vehicle_no': extracted_data.get('vehicle_number', ''),
            'supplier_name': supplier_name,
            'supplier_id': supplier_id,  # Add supplier_id if found
            'product_name': extracted_data.get('product_name', ''),
            'rate': extracted_data.get('rate', 0),
            'bag_quantity': extracted_data.get('bag_count', 0),
            'total_amt': total_amount,
            'bill_no': extracted_data.get('bill_no', ''),
            'po_no': extracted_data.get('po_no', ''),
            'session_id': session_data.get('session_id'),
            'is_up_vehicle': extracted_data.get('is_up_vehicle', False),
            'documents_processed': list(session_data.get('documents_data', {}).keys())
        }
        
        return weight_bridge_data
    
    def create_weight_bridge_entry(self, session_id: str, 
                                 gross_weight: Decimal, 
                                 tare_weight: Decimal,
                                 supplier_id: str = None) -> Dict[str, Any]:
        """Create weight bridge entry from validated OCR data"""
        try:
            # Get session data
            session_data = self.database_service.get_session_data(session_id)
            if not session_data:
                return {
                    'success': False,
                    'error': 'Session not found'
                }
            
            # Check if session is ready for weight bridge
            if session_data.get('status') != OCRDataStatus.READY_FOR_WEIGHT_BRIDGE:
                return {
                    'success': False,
                    'error': 'Session not ready for weight bridge entry'
                }
            
            # Get weight bridge data from session
            weight_bridge_data = session_data.get('weight_bridge_data', {})
            
            # Get supplier - try from weight_bridge_data first, then from parameter
            supplier = None
            if not supplier_id and weight_bridge_data.get('supplier_id'):
                supplier_id = weight_bridge_data.get('supplier_id')
            
            if supplier_id:
                try:
                    supplier = Supplier.objects.get(supplier_id=supplier_id)
                except Supplier.DoesNotExist:
                    return {
                        'success': False,
                        'error': f'Supplier with ID {supplier_id} not found'
                    }
            else:
                # Try to find supplier by name from OCR data
                supplier_name = weight_bridge_data.get('supplier_name', '')
                if supplier_name:
                    try:
                        supplier = Supplier.objects.get(name__iexact=supplier_name)
                    except Supplier.DoesNotExist:
                        return {
                            'success': False,
                            'error': f'Supplier "{supplier_name}" not found in database. Please add this supplier first.'
                        }
                else:
                    return {
                        'success': False,
                        'error': 'No supplier information found in OCR data'
                    }
            
            # Create weight bridge entry
            weight_entry = WeightBridgeEntry(
                vehicle_no=weight_bridge_data.get('vehicle_no', ''),
                gross_weight=gross_weight,
                tare_weight=tare_weight,
                supplier=supplier,
                entry_time=timezone.now(),
                total_amt=weight_bridge_data.get('total_amt', 0),
                bag_quantity=weight_bridge_data.get('bag_quantity', 0),
                rate=weight_bridge_data.get('rate', 0),
                bill_no=weight_bridge_data.get('bill_no', ''),
                po_no=weight_bridge_data.get('po_no', '')
            )
            weight_entry.save()
            
            # Clean up session data after successful weight bridge entry
            self.database_service.delete_session(session_id)
            
            return {
                'success': True,
                'weight_bridge_entry_id': str(weight_entry.weight_entry_id),
                'net_weight': weight_entry.net_weight,
                'message': 'Weight bridge entry created successfully'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Failed to create weight bridge entry: {str(e)}'
            }
    
    def get_validation_summary(self, session_id: str) -> Dict[str, Any]:
        """Get validation summary for a session"""
        session_data = self.database_service.get_session_data(session_id)
        if not session_data:
            return {
                'success': False,
                'error': 'Session not found'
            }
        
        return {
            'success': True,
            'session_id': session_id,
            'status': session_data.get('status'),
            'vehicle_number': session_data.get('vehicle_number'),
            'documents_count': len(session_data.get('documents_data', {})),
            'validation_results': session_data.get('validation_results'),
            'weight_bridge_ready': session_data.get('weight_bridge_ready', False)
        } 