#!/usr/bin/env python3
import requests
import json

# Test the grouped endpoint
def test_grouped_endpoint():
    base_url = "http://localhost:8000"
    
    # First, get a token by logging in
    login_data = {
        "email": "admin@test.com",
        "password": "admin123"
    }
    
    try:
        # Login to get token
        login_response = requests.post(f"{base_url}/api/v1/users/login/", json=login_data)
        print("Login response status:", login_response.status_code)
        
        if login_response.status_code == 200:
            token_data = login_response.json()
            access_token = token_data.get('access')
            print("Got access token:", access_token[:20] + "..." if access_token else "None")
            
            if access_token:
                # Test the grouped endpoint
                headers = {
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json"
                }
                
                grouped_response = requests.get(f"{base_url}/api/v1/order-items/grouped-by-po/", headers=headers)
                print("Grouped endpoint response status:", grouped_response.status_code)
                print("Grouped endpoint response:", json.dumps(grouped_response.json(), indent=2))
                
                return grouped_response.json()
        else:
            print("Login failed:", login_response.text)
            
    except Exception as e:
        print("Error:", str(e))
    
    return None

if __name__ == "__main__":
    test_grouped_endpoint()
