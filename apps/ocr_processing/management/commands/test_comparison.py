from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from apps.ocr_processing.redis_service import OCRRedisService
from apps.ocr_processing.validation_service import OCRValidationService
from apps.ocr_processing.views import OCRProcessingViewSet
from apps.ocr_processing.redis_service import DocumentType
import json
from datetime import datetime

User = get_user_model()


class Command(BaseCommand):
    help = 'Test document comparison with consistent test data'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Starting comparison test...'))
        
        # Get or create a test user
        try:
            user = User.objects.get(email='admin@example.com')
        except User.DoesNotExist:
            self.stdout.write(self.style.ERROR('Test user not found. Please create a user with email admin@example.com'))
            return
        
        # Create Redis service
        redis_service = OCRRedisService()
        
        # Create a test session
        session_id = redis_service.create_ocr_session("UP32AB1234", user)
        self.stdout.write(f'Created test session: {session_id}')
        
        # Test data with consistent values
        test_data = {
            'BILL': {
                'document_type': 'BILL',
                'extracted_data': {
                    'supplier_name': 'Test Supplier Company',
                    'receiver_name': 'Test Receiver Company',
                    'quantity': 1000,  # kg
                    'bag_count': 40,
                    'rate': 2500,
                    'value_of_supply': 2500000,
                    'product_name': 'Wheat',
                    'vehicle_number': 'UP32AB1234',
                    'is_up_vehicle': True
                },
                'validation_data': {
                    'supplier_name': 'Test Supplier Company',
                    'receiver_name': 'Test Receiver Company',
                    'quantity': '1000',
                    'bag_count': '40',
                    'rate': '2500',
                    'value_of_supply': '2500000',
                    'product_name': 'Wheat',
                    'vehicle_number': 'UP32AB1234',
                    'is_up_vehicle': 'true'
                },
                'is_validated': True,
                'status': 'COMPLETED',
                'processed_at': datetime.now().isoformat()
            },
            'NINE_HOUR': {
                'document_type': 'NINE_HOUR',
                'extracted_data': {
                    'supplier_name': 'Test Supplier Company',
                    'receiver_name': 'Test Receiver Company',
                    'weight': 1000,  # kg - matches bill quantity
                    'rate': 2500,
                    'total_amount': 2500000
                },
                'validation_data': {
                    'supplier_name': 'Test Supplier Company',
                    'receiver_name': 'Test Receiver Company',
                    'weight': '1000',
                    'rate': '2500',
                    'total_amount': '2500000'
                },
                'is_validated': True,
                'status': 'COMPLETED',
                'processed_at': datetime.now().isoformat()
            },
            'GATE_PASS': {
                'document_type': 'GATE_PASS',
                'extracted_data': {
                    'supplier_name': 'Test Supplier Company',
                    'receiver_name': 'Test Receiver Company',
                    'weight': 1000,  # kg - matches bill quantity
                    'rate': 2500,
                    'total_amount': 2500000,
                    'product_name': 'Wheat',
                    'vehicle_number': 'UP32AB1234'
                },
                'validation_data': {
                    'supplier_name': 'Test Supplier Company',
                    'receiver_name': 'Test Receiver Company',
                    'weight': '1000',
                    'rate': '2500',
                    'total_amount': '2500000',
                    'product_name': 'Wheat',
                    'vehicle_number': 'UP32AB1234'
                },
                'is_validated': True,
                'status': 'COMPLETED',
                'processed_at': datetime.now().isoformat()
            }
        }
        
        # Store test documents in Redis
        for doc_type, doc_data in test_data.items():
            success = redis_service.store_document_data(
                session_id=session_id,
                document_type=doc_type,
                extracted_data=doc_data['extracted_data'],
                validation_data=doc_data['validation_data'],
                is_validated=doc_data['is_validated']
            )
            if success:
                self.stdout.write(f'Stored {doc_type} document successfully')
            else:
                self.stdout.write(self.style.ERROR(f'Failed to store {doc_type} document'))
        
        # Update session with vehicle info
        redis_service.update_session_vehicle_number(session_id, "UP32AB1234")
        
        # Test validation service
        validation_service = OCRValidationService()
        
        self.stdout.write('\n=== Testing Validation Service ===')
        
        # Test 1: Get session data
        session_data = redis_service.get_session_data(session_id)
        if session_data:
            self.stdout.write('✅ Session data retrieved successfully')
            self.stdout.write(f'Vehicle: {session_data.get("vehicle_number")}')
            self.stdout.write(f'Is UP Vehicle: {session_data.get("is_up_vehicle")}')
            self.stdout.write(f'Documents: {list(session_data.get("documents_data", {}).keys())}')
        else:
            self.stdout.write(self.style.ERROR('❌ Failed to retrieve session data'))
            return
        
        # Test 2: Validate required documents
        validation_result = validation_service._validate_required_documents(session_data)
        self.stdout.write(f'\nRequired Documents Validation: {validation_result}')
        
        if validation_result['success']:
            self.stdout.write('✅ Required documents validation passed')
        else:
            self.stdout.write(self.style.ERROR(f'❌ Required documents validation failed: {validation_result["error"]}'))
        
        # Test 3: Extract and validate data
        extracted_data = validation_service._extract_and_validate_data(session_data)
        self.stdout.write(f'\nData Extraction Result: {extracted_data}')
        
        if extracted_data['success']:
            self.stdout.write('✅ Data extraction and validation passed')
            self.stdout.write(f'Extracted Data Keys: {list(extracted_data["data"].keys())}')
        else:
            self.stdout.write(self.style.ERROR(f'❌ Data extraction failed: {extracted_data["error"]}'))
            if 'validation_errors' in extracted_data:
                self.stdout.write(f'Validation Errors: {extracted_data["validation_errors"]}')
        
        # Test 4: Full validation
        full_validation = validation_service.validate_session(session_id, user)
        self.stdout.write(f'\nFull Validation Result: {full_validation}')
        
        if full_validation['success']:
            self.stdout.write('✅ Full validation passed!')
            self.stdout.write(f'Weight Bridge Data: {full_validation.get("weight_bridge_data", {})}')
        else:
            self.stdout.write(self.style.ERROR(f'❌ Full validation failed: {full_validation["error"]}'))
        
        # Clean up
        redis_service.delete_session(session_id)
        self.stdout.write(f'\nCleaned up test session: {session_id}')
        
        self.stdout.write(self.style.SUCCESS('\n=== Test Complete ==='))
