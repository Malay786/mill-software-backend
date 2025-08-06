"""
Gemini AI Service for OCR processing
"""
import json
import base64
from typing import Dict, Any, Optional
import google.generativeai as genai
from django.conf import settings
from PIL import Image
import io


class GeminiOCRService:
    """Service class for processing documents using Gemini AI"""
    
    def __init__(self):
        # Configure Gemini API
        api_key = getattr(settings, 'GEMINI_API_KEY', None)
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in settings")
        
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-1.5-flash')
    
    def process_bill_document(self, image_file) -> Dict[str, Any]:
        """
        Process Bill document and extract relevant data
        """
        prompt = """
        Analyze this bill/invoice document and extract the following information in JSON format:
        
        {
            "supplier_name": "Name of the supplier/sender",
            "receiver_name": "Name of the receiver",
            "quantity": "Quantity of goods (numeric value only)",
            "bag_count": "Number of bags (numeric value only)",
            "hsn_code": "HSN code",
            "rate": "Rate per unit (numeric value only)",
            "value_of_supply": "Total value of supply (numeric value only)",
            "product_name": "Product/commodity name",
            "vehicle_number": "Vehicle registration number",
            "sender_gst_number": "Sender's GST number",
            "receiver_gst_number": "Receiver's GST number",
            "state": "State (UP or xUP)",
            "scanned_weight": "Weight mentioned in document (numeric value only)",
            "confidence_score": "Your confidence in the extraction (0-100)"
        }
        
        Important:
        - Extract only the values, no additional text
        - For numeric fields, provide only numbers (no units)
        - If a field is not found, use empty string ""
        - If a numeric field is not found, use null
        - Be very precise with GST numbers and vehicle numbers
        - State should be exactly "UP" or "xUP"
        """
        
        return self._process_image_with_prompt(image_file, prompt)
    
    def process_nine_hour_document(self, image_file) -> Dict[str, Any]:
        """
        Process 9-Hour document and extract relevant data
        """
        prompt = """
        Analyze this 9-hour form document and extract the following information in JSON format:
        
        {
            "supplier_name": "Name of the supplier/sender",
            "receiver_name": "Name of the receiver",
            "rate": "Rate mentioned (numeric value only)",
            "total_amount": "Total amount (numeric value only)",
            "sender_mandi_license": "Sender's mandi license number",
            "receiver_mandi_license": "Receiver's mandi license number",
            "weight": "Weight mentioned (numeric value only)",
            "confidence_score": "Your confidence in the extraction (0-100)"
        }
        
        Important:
        - Extract only the values, no additional text
        - For numeric fields, provide only numbers (no units)
        - If a field is not found, use empty string ""
        - If a numeric field is not found, use null
        - Be very precise with license numbers
        """
        
        return self._process_image_with_prompt(image_file, prompt)
    
    def process_gate_pass_document(self, image_file) -> Dict[str, Any]:
        """
        Process Gate Pass document and extract relevant data
        """
        prompt = """
        Analyze this gate pass document and extract the following information in JSON format:
        
        {
            "supplier_name": "Name of the supplier/sender",
            "receiver_name": "Name of the receiver",
            "rate": "Rate mentioned (numeric value only)",
            "total_amount": "Total amount (numeric value only)",
            "product_name": "Product/commodity name",
            "vehicle_number": "Vehicle registration number",
            "weight": "Weight mentioned (numeric value only)",
            "bag_count": "Number of bags (numeric value only)",
            "confidence_score": "Your confidence in the extraction (0-100)"
        }
        
        Important:
        - Extract only the values, no additional text
        - For numeric fields, provide only numbers (no units)
        - If a field is not found, use empty string ""
        - If a numeric field is not found, use null
        - Be very precise with vehicle numbers
        """
        
        return self._process_image_with_prompt(image_file, prompt)
    
    def process_anuyog_patra_document(self, image_file) -> Dict[str, Any]:
        """
        Process Anuyog Patra document and extract relevant data
        """
        prompt = """
        Analyze this Anuyog Patra document and extract the following information in JSON format:
        
        {
            "supplier_name": "Name of the supplier/sender",
            "receiver_name": "Name of the receiver",
            "reference_number": "Reference or document number",
            "date_issued": "Date of issue (YYYY-MM-DD format)",
            "additional_data": "Any other relevant information as key-value pairs",
            "confidence_score": "Your confidence in the extraction (0-100)"
        }
        
        Important:
        - Extract only the values, no additional text
        - For date, use YYYY-MM-DD format
        - If a field is not found, use empty string ""
        - For additional_data, include any other relevant information found
        """
        
        return self._process_image_with_prompt(image_file, prompt)
    
    def _process_image_with_prompt(self, image_file, prompt: str) -> Dict[str, Any]:
        """
        Internal method to process image with given prompt
        """
        try:
            # Prepare image for Gemini API
            if hasattr(image_file, 'read'):
                image_data = image_file.read()
            else:
                image_data = image_file
            
            # Convert to PIL Image if needed
            if isinstance(image_data, bytes):
                image = Image.open(io.BytesIO(image_data))
            else:
                image = image_data
            
            # Generate response using Gemini
            response = self.model.generate_content([prompt, image])
            
            # Parse JSON response
            response_text = response.text.strip()
            
            # Clean up response text (remove markdown formatting if present)
            if response_text.startswith('```json'):
                response_text = response_text[7:-3]
            elif response_text.startswith('```'):
                response_text = response_text[3:-3]
            
            # Parse JSON
            extracted_data = json.loads(response_text)
            
            return {
                'success': True,
                'data': extracted_data,
                'raw_response': response.text,
                'confidence_score': extracted_data.get('confidence_score', 0)
            }
            
        except json.JSONDecodeError as e:
            return {
                'success': False,
                'error': f'JSON parsing error: {str(e)}',
                'raw_response': response.text if 'response' in locals() else '',
                'confidence_score': 0
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'OCR processing error: {str(e)}',
                'raw_response': '',
                'confidence_score': 0
            }
    
    def compare_documents(self, doc1_data: Dict, doc2_data: Dict, comparison_fields: list) -> Dict[str, Any]:
        """
        Compare two documents and return matching/mismatching fields
        """
        matching_fields = []
        mismatching_fields = []
        
        for field in comparison_fields:
            if field in doc1_data and field in doc2_data:
                value1 = str(doc1_data[field]).strip().lower()
                value2 = str(doc2_data[field]).strip().lower()
                
                if value1 == value2 and value1 != "":
                    matching_fields.append({
                        'field': field,
                        'value': doc1_data[field]
                    })
                else:
                    mismatching_fields.append({
                        'field': field,
                        'value1': doc1_data[field],
                        'value2': doc2_data[field]
                    })
        
        total_fields = len(comparison_fields)
        match_percentage = (len(matching_fields) / total_fields * 100) if total_fields > 0 else 0
        
        return {
            'matching_fields': matching_fields,
            'mismatching_fields': mismatching_fields,
            'match_percentage': round(match_percentage, 2),
            'can_proceed': len(mismatching_fields) == 0
        }