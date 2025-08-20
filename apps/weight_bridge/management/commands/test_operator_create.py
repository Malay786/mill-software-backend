from django.core.management.base import BaseCommand
from django.test import Client
from django.contrib.auth import get_user_model
from apps.weight_bridge.models import WeightBridgeEntry, Supplier
from apps.suppliers.models import Supplier as SupplierModel
from apps.users.models import User
from django.test.utils import override_settings
import json
import uuid

User = get_user_model()

class Command(BaseCommand):
    help = 'Test the operator create deduction endpoint'

    def handle(self, *args, **options):
        self.stdout.write("Testing operator create deduction endpoint...")
        
        # Create test client with proper settings
        with override_settings(ALLOWED_HOSTS=['testserver', 'localhost', '127.0.0.1']):
            client = Client()
            
            # Create a test user for authentication
            try:
                user = User.objects.get(email='admin@example.com')
                self.stdout.write("Using existing admin user")
            except User.DoesNotExist:
                user = User.objects.create_user(
                    email='admin@example.com',
                    name='Test Admin',
                    password='admin123',
                    role='ADMIN'
                )
                self.stdout.write("Created new admin user")
            
            # Create a test supplier if it doesn't exist
            try:
                supplier = SupplierModel.objects.get(license_no='TEST001')
            except SupplierModel.DoesNotExist:
                supplier = SupplierModel.objects.create(
                    name='Test Supplier',
                    license_no='TEST001',
                    gst_no='GST123456789',
                    mandi_samiti_name='Test Mandi'
                )
            
            # Create a test weight bridge entry
            weight_entry_id = uuid.uuid4()
            weight_entry = WeightBridgeEntry.objects.create(
                weight_entry_id=weight_entry_id,
                vehicle_no='TEST123',
                gross_weight=1000.00,
                tare_weight=200.00,
                net_weight=800.00,
                bill_weight=800.00,
                supplier=supplier,
                entry_time='2024-01-15T10:30:00Z',
                total_amt=8000.00,
                bag_quantity=100,
                rate=10.00,
                po_no='PO-2024-0001',
                truckout=True
            )
            
            self.stdout.write(f"Created test weight bridge entry: {weight_entry_id}")
            
            # Login to get access token
            login_data = {
                'email': 'admin@example.com',
                'password': 'admin123'
            }
            
            login_response = client.post('/api/v1/users/auth/login/', login_data, content_type='application/json')
            
            if login_response.status_code != 200:
                self.stdout.write(self.style.ERROR(f"Login failed: {login_response.content}"))
                return
            
            login_data = login_response.json()
            access_token = login_data.get('access')
            
            if not access_token:
                self.stdout.write(self.style.ERROR("No access token received"))
                return
            
            self.stdout.write("Successfully logged in and got access token")
            
            # Test payload
            test_payload = {
                "weight_entry_id": str(weight_entry_id),
                "protein_deductions": [
                    {
                        "stack_no": 1,
                        "protein_percentage": "12.50",
                        "remark": "Sample 1"
                    }
                ],
                "moisture_deductions": [
                    {
                        "stack_no": 1,
                        "moisture_percentage": "8.20",
                        "remark": "Sample 1"
                    }
                ]
            }
            
            # Make the API call
            headers = {
                'HTTP_AUTHORIZATION': f'Bearer {access_token}',
                'content_type': 'application/json'
            }
            
            self.stdout.write("Making API call to operator_create endpoint...")
            self.stdout.write(f"Payload: {json.dumps(test_payload, indent=2)}")
            
            response = client.post(
                '/api/v1/weight-bridge/deductions/operator_create/',
                data=json.dumps(test_payload),
                **headers
            )
            
            self.stdout.write(f"Response status: {response.status_code}")
            self.stdout.write(f"Response content: {response.content.decode()}")
            
            if response.status_code == 201:
                self.stdout.write(self.style.SUCCESS("✅ Operator create endpoint test PASSED!"))
                
                # Parse response to show created deduction details
                response_data = response.json()
                deduction = response_data.get('deduction', {})
                
                self.stdout.write("\nCreated deduction details:")
                self.stdout.write(f"Deduction ID: {deduction.get('deduction_id')}")
                self.stdout.write(f"Protein deductions: {len(deduction.get('protein_deductions', []))}")
                self.stdout.write(f"Moisture deductions: {len(deduction.get('moisture_deductions', []))}")
                self.stdout.write(f"Bardana deductions: {len(deduction.get('bardana_deductions', []))}")
                self.stdout.write(f"Extra deductions: {len(deduction.get('extra_deductions', []))}")
                
            else:
                self.stdout.write(self.style.ERROR("❌ Operator create endpoint test FAILED!"))
            
            # Clean up test data
            self.stdout.write("\nCleaning up test data...")
            WeightBridgeEntry.objects.filter(weight_entry_id=weight_entry_id).delete()
            self.stdout.write("Test completed!")
