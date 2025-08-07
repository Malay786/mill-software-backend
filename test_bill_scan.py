import requests
import json

# Configuration
BASE_URL = "http://localhost:8000/api/v1"
EMAIL = "skm808478@gmail.com"
PASSWORD = "sk246810"

def login():
    """Login and get access token"""
    url = f"{BASE_URL}/users/auth/login/"
    data = {
        "email": EMAIL,
        "password": PASSWORD
    }
    
    response = requests.post(url, json=data)
    if response.status_code == 200:
        return response.json()['access']
    else:
        print(f"Login failed: {response.text}")
        return None

def create_session(token):
    """Create OCR session"""
    url = f"{BASE_URL}/ocr/create-session/"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    response = requests.post(url, headers=headers, json={})
    if response.status_code == 201:
        return response.json()['data']['session_id']
    else:
        print(f"Session creation failed: {response.text}")
        return None

def scan_bill(token, session_id):
    """Scan bill document"""
    url = f"{BASE_URL}/ocr/scan/bill/"
    headers = {
        "Authorization": f"Bearer {token}"
    }
    
    files = {
        'session_id': (None, session_id),
        'image': ('test.jpg', open('test_images/test.jpg', 'rb'), 'image/jpeg')
    }
    
    response = requests.post(url, headers=headers, files=files)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text}")
    return response

def main():
    print("Testing OCR Bill Scanning...")
    
    # Step 1: Login
    print("\n1. Logging in...")
    token = login()
    if not token:
        return
    print("✓ Login successful")
    
    # Step 2: Create session
    print("\n2. Creating session...")
    session_id = create_session(token)
    if not session_id:
        return
    print(f"✓ Session created: {session_id}")
    
    # Step 3: Scan bill
    print("\n3. Scanning bill...")
    result = scan_bill(token, session_id)
    
    if result.status_code == 201:
        print("✓ Bill scanning successful!")
        response_data = result.json()
        print(f"Vehicle Number: {response_data.get('data', {}).get('vehicle_number')}")
        print(f"Is UP Vehicle: {response_data.get('data', {}).get('is_up_vehicle')}")
        print(f"Required Documents: {response_data.get('data', {}).get('required_documents')}")
    else:
        print("✗ Bill scanning failed")

if __name__ == "__main__":
    main() 