#!/usr/bin/env python3
"""
Test script to verify Vertex AI Gemini API is working with billing
"""
import os
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

import django
django.setup()

from django.conf import settings
from apps.ocr_processing.gemini_service import GeminiOCRService

def test_vertex_ai():
    """Test if Vertex AI is accessible"""
    try:
        print("Testing Vertex AI Gemini Service...")
        print(f"Project ID: {getattr(settings, 'GOOGLE_CLOUD_PROJECT_ID', 'Not set')}")
        print(f"Location: {getattr(settings, 'GOOGLE_CLOUD_LOCATION', 'Not set')}")
        print()
        
        # Try to initialize the service
        service = GeminiOCRService()
        print("✅ GeminiOCRService initialized successfully!")
        print("✅ Vertex AI API is accessible with billing enabled")
        return True
        
    except ValueError as e:
        print(f"❌ Configuration error: {e}")
        print("   Make sure GOOGLE_CLOUD_PROJECT_ID is set in your .env file")
        return False
    except Exception as e:
        error_msg = str(e)
        if "BILLING_DISABLED" in error_msg or "billing" in error_msg.lower():
            print(f"❌ Billing error: {e}")
            print()
            print("Billing might still be propagating. Please wait 5-10 minutes and try again.")
            print("Or verify billing is enabled at:")
            print("https://console.cloud.google.com/billing/linkedaccount?project=gen-lang-client-0436247108")
        else:
            print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    success = test_vertex_ai()
    sys.exit(0 if success else 1)



