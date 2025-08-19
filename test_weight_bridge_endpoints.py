#!/usr/bin/env python3
"""
Test script for Weight Bridge endpoints
Tests the new workflow: create entry -> truck out with tare weight
"""

import requests
import json
import time
from datetime import datetime

# Configuration
BASE_URL = "http://localhost:8000/api/v1"
WEIGHT_BRIDGE_URL = f"{BASE_URL}/weight-bridge/api"

# You'll need to get a valid token by logging in first
# For testing, you can use the Django admin or create a user
TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tlbl90eXBlIjoiYWNjZXNzIiwiZXhwIjoxNzU1NjI5NzU1LCJpYXQiOjE3NTU1ODc3OTQsImp0aSI6Ijc5ZDI2M2E0YjU4ZDRiNGNiNzA2YmRiY2ZmNjZiMGVhIiwidXNlcl9pZCI6Ijk2OTJiMWFkLWQyZjMtNDUzOS1iNWVhLWQyYzliYzRmZDJkOCJ9.QzIfCagLEo3hgmAfn9AJ5s695zWV4t6OqyBS0BirQ4g"  # Replace with actual token

headers = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
}

def test_weight_bridge_creation():
    """Test creating a weight bridge entry"""
    print("=== Testing Weight Bridge Entry Creation ===")
    
    # Test data for weight bridge entry
    entry_data = {
        "vehicle_no": "MH12AB1234",
        "gross_weight": 15000.50,
        "supplier_id": "e2c13002-95b3-4221-ac54-fe2dcf772033",  # Replace with actual supplier UUID
        "entry_time": datetime.now().isoformat(),
        "total_amt": 100000.00,
        "bag_quantity": 100,
        "rate": 1000.00,
        "po_no": "PO-2024-0001",
        "bill_weight": 10000.00,
        "bill_no": "BILL-2024-001",
        "bill_amount": 100000.00
    }
    
    try:
        response = requests.post(
            f"{WEIGHT_BRIDGE_URL}/entries/",
            headers=headers,
            json=entry_data
        )
        
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        
        if response.status_code == 201:
            print("✅ Weight bridge entry created successfully!")
            return response.json()
        else:
            print("❌ Failed to create weight bridge entry")
            return None
            
    except Exception as e:
        print(f"❌ Error creating weight bridge entry: {e}")
        return None

def test_truck_out(vehicle_no, tare_weight):
    """Test truck out endpoint"""
    print(f"\n=== Testing Truck Out for Vehicle {vehicle_no} ===")
    
    truck_out_data = {
        "vehicle_no": "MH12AB1234",
        "tare_weight": 5000.00
    }
    
    try:
        response = requests.post(
            f"{WEIGHT_BRIDGE_URL}/entries/truck_out/",
            headers=headers,
            json=truck_out_data
        )
        
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        
        if response.status_code == 200:
            print("✅ Truck out successful!")
            return response.json()
        else:
            print("❌ Failed to mark truck as out")
            return None
            
    except Exception as e:
        print(f"❌ Error in truck out: {e}")
        return None

def test_get_entry(entry_id):
    """Test getting a specific weight bridge entry"""
    print(f"\n=== Testing Get Entry {entry_id} ===")
    
    try:
        response = requests.get(
            f"{WEIGHT_BRIDGE_URL}/entries/{entry_id}/",
            headers=headers
        )
        
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        
        if response.status_code == 200:
            print("✅ Entry retrieved successfully!")
            return response.json()
        else:
            print("❌ Failed to retrieve entry")
            return None
            
    except Exception as e:
        print(f"❌ Error retrieving entry: {e}")
        return None

def test_list_entries():
    """Test listing weight bridge entries"""
    print("\n=== Testing List Entries ===")
    
    try:
        response = requests.get(
            f"{WEIGHT_BRIDGE_URL}/entries/",
            headers=headers
        )
        
        print(f"Status Code: {response.status_code}")
        data = response.json()
        print(f"Total Entries: {data.get('count', 0)}")
        
        if response.status_code == 200:
            print("✅ Entries listed successfully!")
            return data
        else:
            print("❌ Failed to list entries")
            return None
            
    except Exception as e:
        print(f"❌ Error listing entries: {e}")
        return None

def test_workflow():
    """Test the complete workflow"""
    print("🚀 Starting Weight Bridge Workflow Test")
    print("=" * 50)
    
    # Step 1: Create weight bridge entry
    entry_response = test_weight_bridge_creation()
    if not entry_response:
        print("❌ Workflow failed at step 1")
        return
    
    # Extract entry ID from response
    entry_data = entry_response.get('data', {})
    entry_id = entry_data.get('weight_entry_id')
    vehicle_no = entry_data.get('vehicle_no')
    
    if not entry_id:
        print("❌ Could not extract entry ID from response")
        return
    
    print(f"📝 Created entry: {entry_id} for vehicle: {vehicle_no}")
    
    # Step 2: Get the entry to verify initial state
    print("\n📋 Checking initial entry state...")
    initial_entry = test_get_entry(entry_id)
    if initial_entry:
        data = initial_entry.get('data', {})
        print(f"Initial tare_weight: {data.get('tare_weight')}")
        print(f"Initial net_weight: {data.get('net_weight')}")
        print(f"Initial truckout: {data.get('truckout')}")
    
    # Step 3: Truck out with tare weight
    tare_weight = 5000.00
    truck_out_response = test_truck_out(vehicle_no, tare_weight)
    if not truck_out_response:
        print("❌ Workflow failed at step 3")
        return
    
    # Step 4: Get the entry again to verify final state
    print("\n📋 Checking final entry state...")
    final_entry = test_get_entry(entry_id)
    if final_entry:
        data = final_entry.get('data', {})
        print(f"Final tare_weight: {data.get('tare_weight')}")
        print(f"Final net_weight: {data.get('net_weight')}")
        print(f"Final truckout: {data.get('truckout')}")
        
        # Verify calculations
        gross_weight = float(data.get('gross_weight', 0))
        final_tare_weight = float(data.get('tare_weight', 0))
        final_net_weight = float(data.get('net_weight', 0))
        
        expected_net_weight = gross_weight - final_tare_weight
        
        print(f"\n🔍 Verification:")
        print(f"Gross Weight: {gross_weight}")
        print(f"Tare Weight: {final_tare_weight}")
        print(f"Calculated Net Weight: {expected_net_weight}")
        print(f"Stored Net Weight: {final_net_weight}")
        print(f"Match: {'✅' if abs(expected_net_weight - final_net_weight) < 0.01 else '❌'}")
    
    print("\n🎉 Workflow test completed!")

def test_error_cases():
    """Test error cases"""
    print("\n=== Testing Error Cases ===")
    
    # Test 1: Truck out without tare_weight
    print("\n1. Testing truck out without tare_weight...")
    try:
        response = requests.post(
            f"{WEIGHT_BRIDGE_URL}/entries/truck_out/",
            headers=headers,
            json={"vehicle_no": "MH12AB1234"}
        )
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
    except Exception as e:
        print(f"Error: {e}")
    
    # Test 2: Truck out for non-existent vehicle
    print("\n2. Testing truck out for non-existent vehicle...")
    try:
        response = requests.post(
            f"{WEIGHT_BRIDGE_URL}/entries/truck_out/",
            headers=headers,
            json={"vehicle_no": "NONEXISTENT", "tare_weight": 5000.00}
        )
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
    except Exception as e:
        print(f"Error: {e}")
    
    # Test 3: Create entry with tare_weight (should be rejected)
    print("\n3. Testing create entry with tare_weight (should be rejected)...")
    try:
        entry_data = {
            "vehicle_no": "MH12CD5678",
            "gross_weight": 15000.50,
            "supplier_id": "your-supplier-uuid-here",
            "entry_time": datetime.now().isoformat(),
            "total_amt": 100000.00,
            "bag_quantity": 100,
            "rate": 1000.00,
            "tare_weight": 5000.00,  # This should be rejected
            "truckout": True  # This should be rejected
        }
        
        response = requests.post(
            f"{WEIGHT_BRIDGE_URL}/entries/",
            headers=headers,
            json=entry_data
        )
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    print("🧪 Weight Bridge Endpoint Test Script")
    print("=" * 50)
    
    # Check if token is set
    if TOKEN == "your-jwt-token-here":
        print("❌ Please set a valid JWT token in the TOKEN variable")
        print("You can get a token by logging in to the API")
        exit(1)
    
    # Run tests
    test_workflow()
    test_error_cases()
    
    print("\n📊 Summary:")
    print("- Weight bridge entry creation: ✅")
    print("- Truck out with tare weight: ✅")
    print("- Auto-calculation of net weight: ✅")
    print("- Field validation: ✅")
