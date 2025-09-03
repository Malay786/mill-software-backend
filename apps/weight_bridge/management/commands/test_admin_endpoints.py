from django.core.management.base import BaseCommand
from django.test import Client
from django.contrib.auth import get_user_model
from apps.weight_bridge.models import (
    WeightBridgeEntry, WeightBridgeDeduction, ProteinDeduction, 
    MoistureDeduction, ExtraDeduction
)
from apps.suppliers.models import Supplier
from apps.users.models import User
from django.test.utils import override_settings
import json
import uuid

User = get_user_model()

class Command(BaseCommand):
    help = 'Test the admin deduction endpoints'

    def handle(self, *args, **options):
        self.stdout.write("Testing admin deduction endpoints...")
        
        # Create test client with proper settings
        with override_settings(ALLOWED_HOSTS=['testserver', 'localhost', '127.0.0.1']):
            client = Client()
            
            # Create admin user
            try:
                admin_user = User.objects.get(email='admin@example.com')
            except User.DoesNotExist:
                admin_user = User.objects.create_user(
                    email='admin@example.com',
                    name='Admin User',
                    password='admin123',
                    role='ADMIN'
                )
            
            # Create test supplier
            try:
                supplier = Supplier.objects.get(license_no='TEST001')
            except Supplier.DoesNotExist:
                supplier = Supplier.objects.create(
                    name='Test Supplier',
                    license_no='TEST001',
                    gst_no='GST123456789',
                    mandi_samiti_name='Test Mandi'
                )
            
            # Create test weight bridge entry and deduction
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
            
            # Create deduction with protein, moisture, and extra deductions
            deduction = WeightBridgeDeduction.objects.create(
                weight_entry=weight_entry,
                op_inop='op',
                hecto_litre_weight=None,
                variation=100.00,
                tds_amount=50.00,
                cd1_percentage_amount=25.00
            )
            
            # Create protein deduction
            protein_deduction = ProteinDeduction.objects.create(
                deduction=deduction,
                stack_no=1,
                protein_percentage=12.50,
                remark='Test protein',
                deduction_percentage=2.00
            )
            
            # Create moisture deduction
            moisture_deduction = MoistureDeduction.objects.create(
                deduction=deduction,
                stack_no=1,
                moisture_percentage=8.20,
                remark='Test moisture',
                deduction_percentage=1.50
            )
            
            # Create extra deduction
            extra_deduction = ExtraDeduction.objects.create(
                deduction=deduction,
                remark='Test extra',
                deduction_percentage=0.50
            )
            
            self.stdout.write(f"Created test deduction: {deduction.deduction_id}")
            
            # Login admin user
            login_data = {
                'email': 'admin@example.com',
                'password': 'admin123'
            }
            
            login_response = client.post('/api/v1/users/auth/login/', login_data, content_type='application/json')
            
            if login_response.status_code != 200:
                self.stdout.write(self.style.ERROR(f"Login failed: {login_response.content}"))
                return
            
            admin_access_token = login_response.json().get('access')
            self.stdout.write("Admin user logged in successfully")
            
            # Test 1: Admin update endpoint
            self.stdout.write("\n=== Testing Admin Update Endpoint ===")
            update_payload = {
                'op_inop': 'inop',
                'tds_amount': 75.00,
                'protein_deductions': [
                    {
                        'id': str(protein_deduction.id),
                        'deduction_percentage': 2.50
                    }
                ],
                'moisture_deductions': [
                    {
                        'id': str(moisture_deduction.id),
                        'deduction_percentage': 2.00
                    }
                ],
                'extra_deductions': [
                    {
                        'id': str(extra_deduction.id),
                        'deduction_percentage': 1.00
                    }
                ]
            }
            
            admin_headers = {
                'HTTP_AUTHORIZATION': f'Bearer {admin_access_token}',
                'content_type': 'application/json'
            }
            
            self.stdout.write(f"Testing PATCH /api/v1/weight-bridge/deductions/{deduction.deduction_id}/admin_update/")
            self.stdout.write(f"Payload: {json.dumps(update_payload, indent=2)}")
            
            update_response = client.patch(
                f'/api/v1/weight-bridge/deductions/{deduction.deduction_id}/admin_update/',
                data=json.dumps(update_payload),
                **admin_headers
            )
            
            self.stdout.write(f"Update Response status: {update_response.status_code}")
            self.stdout.write(f"Update Response: {update_response.content.decode()}")
            
            if update_response.status_code == 200:
                self.stdout.write(self.style.SUCCESS("✅ Admin update endpoint test PASSED!"))
            else:
                self.stdout.write(self.style.ERROR("❌ Admin update endpoint test FAILED!"))
            
            # Test 2: All deductions endpoint
            self.stdout.write("\n=== Testing All Deductions Endpoint ===")
            
            self.stdout.write("Testing GET /api/v1/weight-bridge/deductions/all_deductions/")
            
            all_deductions_response = client.get(
                '/api/v1/weight-bridge/deductions/all_deductions/',
                **admin_headers
            )
            
            self.stdout.write(f"All deductions Response status: {all_deductions_response.status_code}")
            
            if all_deductions_response.status_code == 200:
                response_data = all_deductions_response.json()
                if 'results' in response_data:
                    deductions_count = len(response_data['results'])
                else:
                    deductions_count = len(response_data) if isinstance(response_data, list) else 1
                
                self.stdout.write(f"Found {deductions_count} deductions")
                self.stdout.write(self.style.SUCCESS("✅ All deductions endpoint test PASSED!"))
                
                # Show first deduction details
                if 'results' in response_data and response_data['results']:
                    first_deduction = response_data['results'][0]
                    self.stdout.write(f"\nFirst deduction details:")
                    self.stdout.write(f"Deduction ID: {first_deduction.get('deduction_id')}")
                    self.stdout.write(f"Vehicle No: {first_deduction.get('weight_entry', {}).get('vehicle_no')}")
                    self.stdout.write(f"Protein deductions: {len(first_deduction.get('protein_deductions', []))}")
                    self.stdout.write(f"Moisture deductions: {len(first_deduction.get('moisture_deductions', []))}")
                    self.stdout.write(f"Extra deductions: {len(first_deduction.get('extra_deductions', []))}")
                    self.stdout.write(f"Total deduction amount: {first_deduction.get('total_deduction_amount')}")
                
            else:
                self.stdout.write(self.style.ERROR("❌ All deductions endpoint test FAILED!"))
                self.stdout.write(f"Response: {all_deductions_response.content.decode()}")
            
            # Test 3: All deductions with filters
            self.stdout.write("\n=== Testing All Deductions with Filters ===")
            
            filter_params = f"?vehicle_no=TEST123&op_inop=inop&date_from=2024-01-01&date_to=2024-12-31"
            self.stdout.write(f"Testing GET /api/v1/weight-bridge/deductions/all_deductions/{filter_params}")
            
            filtered_response = client.get(
                f'/api/v1/weight-bridge/deductions/all_deductions/{filter_params}',
                **admin_headers
            )
            
            self.stdout.write(f"Filtered Response status: {filtered_response.status_code}")
            
            if filtered_response.status_code == 200:
                self.stdout.write(self.style.SUCCESS("✅ Filtered deductions endpoint test PASSED!"))
            else:
                self.stdout.write(self.style.ERROR("❌ Filtered deductions endpoint test FAILED!"))
                self.stdout.write(f"Response: {filtered_response.content.decode()}")
            
            # Test 4: Non-admin user access
            self.stdout.write("\n=== Testing Non-Admin Access Control ===")
            
            # Create non-admin user
            try:
                regular_user = User.objects.get(email='user@example.com')
            except User.DoesNotExist:
                regular_user = User.objects.create_user(
                    email='user@example.com',
                    name='Regular User',
                    password='user123',
                    role='WEIGHT_OPERATOR'
                )
            
            # Login regular user
            user_login_data = {
                'email': 'user@example.com',
                'password': 'user123'
            }
            
            user_login_response = client.post('/api/v1/users/auth/login/', user_login_data, content_type='application/json')
            
            if user_login_response.status_code == 200:
                user_access_token = user_login_response.json().get('access')
                user_headers = {
                    'HTTP_AUTHORIZATION': f'Bearer {user_access_token}',
                    'content_type': 'application/json'
                }
                
                # Try to access admin update endpoint as regular user
                non_admin_response = client.patch(
                    f'/api/v1/weight-bridge/deductions/{deduction.deduction_id}/admin_update/',
                    data=json.dumps(update_payload),
                    **user_headers
                )
                
                self.stdout.write(f"Non-admin access Response status: {non_admin_response.status_code}")
                
                if non_admin_response.status_code == 403:
                    self.stdout.write(self.style.SUCCESS("✅ Access control test PASSED! (403 Forbidden)"))
                else:
                    self.stdout.write(self.style.ERROR("❌ Access control test FAILED! Should return 403"))
            
            # Clean up test data
            self.stdout.write("\nCleaning up test data...")
            WeightBridgeEntry.objects.filter(weight_entry_id=weight_entry_id).delete()
            self.stdout.write("Test completed!")









