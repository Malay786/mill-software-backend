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
            "supplier_name": "Name of the supplier/sender (व्यापारी/vyapari in Hindi) (MUST be in English only)",
            "receiver_name": "Name of the receiver (क्रेता/kreta in Hindi) (MUST be in English only)",
            "bill_no": "Bill number/invoice number",
            "bill_date": "Bill date in DD-MM-YYYY format (look for bill date/invoice date/document date)",
            "po_no": "Purchase order number (if mentioned)",
            "quantity": "Quantity/weight of goods in quintals/kg (numeric value only) - this is the WEIGHT",
            "bag_count": "Number of bags (numeric value only) - separate from quantity/weight",
            "hsn_code": "HSN code",
            "rate": "Rate per unit (numeric value only)",
            "value_of_supply": "Total value of supply (numeric value only)",
            "product_name": "Product/commodity name (MUST be in English only - translate Hindi to English)",
            "vehicle_number": "Vehicle registration number",
            "sender_gst_number": "Supplier's GST number (व्यापारी का GST नंबर) - this is the SUPPLIER's GST, not receiver's",
            "receiver_gst_number": "Receiver's GST number (क्रेता का GST नंबर)",
            "state": "State (UP or xUP)",
            "nine_hour_no": "9R number if mentioned",
            "gate_pass_no": "Gate pass number if mentioned",
            "anugya_patra_no": "Anugya Patra number if mentioned",
            "confidence_score": "Your confidence in the extraction (0-100)"
        }
        
        CRITICAL INSTRUCTIONS:
        - ALL text fields MUST be in English only
        - If you see Hindi text, you MUST translate it to English
        - If the product is written in Hindi (e.g., "गेहूँ"), translate it to English (Wheat).
        - Common translations: "gehu" → "wheat", "chawal" → "rice", "makka" → "corn", "jowar" → "sorghum"
        - If both Hindi and English are present (e.g., wheat (गेहूँ)), keep only the English part (Wheat).
        - Use singular form (e.g., Wheat not Wheats).
        - Do not include extra words like "bags", "quintal", "kg" — only the commodity name.
        - Look for the product/commodity name in columns labeled as "Description", "Nirdirisht Krishi Utpadan Ka Vivran (निर्दिष्ट कृषि उत्पादन का विवरण)", "Krishi Utpadan Ka Naam (कृषि उत्पादन का नाम)", or "Maal Ka Vivaran (माल का विवरण)". 
        - Supplier names in Hindi must be translated to English
        - IMPORTANT: "sender_gst_number" refers to the SUPPLIER's GST number (व्यापारी का GST नंबर), not the receiver's
        - Look for GST numbers near supplier/sender information (व्यापारी/vyapari section)
        - Extract only the values, no additional text
        - For numeric fields, provide only numbers (no units)
        - If a field is not found, use empty string ""
        - If a numeric field is not found, use null
        - Quantity field represents WEIGHT, not bag count
        - Bag count is separate from quantity/weight
        - search/find bag count in columns like बैग, बैग की संख्या, बंडल की संख्या, etc.
        - Do not guess or put random values if data is not clearly visible
        - Only extract document numbers if they are explicitly mentioned
        - Be very precise with GST numbers and vehicle numbers
        - State should be exactly "UP" or "xUP"
        - For bill_date, look for date fields near bill number or at the top of the document
        - Convert any date format to DD-MM-YYYY (e.g., "15/03/2024" or "15-03-2024" → "15-03-2024")
        - If month is in text format, convert to numbers (e.g., "15 Mar 2024" → "15-03-2024")
        
        WEIGHT AND RATE IDENTIFICATION GUIDELINES:
        - Rate will always be mostly 4-digit like 2650 (can be 3-4 digits)
        - Find rate in columns like दर (प्रति क्विंटल), Rate
        - Weight will most probably be 3-digit (like 450, 675) but can also be 4-digit (like 1250)
        - search quantity/weight in columns like तौल, मात्रा, माप, Qty, वजन
        - To verify: amount = rate × weight (use this formula to cross-check values)
        - Look for numbers that appear to represent weight/quantity in quintals
        - Focus on numbers that make sense as weight measurements and rates for agricultural commodities
        - For total amount or value of supply, check under:"धनराशि", "Amount", "Total"
        
        VEHICLE NUMBER FORMAT:
        - Vehicle numbers follow format: UP55A1396 (2 letters + 2 numbers + 1 letter + 4 numbers)
        - If the vehicle number contains separators like / or - (e.g., UP76/K8096, UP76-K8096), remove them and return the cleaned format (UP76K8096).
        - Examples: UP55A1396, UP12B5678, UP99X1234
        - Look for patterns starting with "UP" followed by numbers and letters
        - Extract the complete vehicle number exactly as written
        - Do not add spaces or modify the format
        - Always output in uppercase.
        
        
        DOCUMENT NUMBER FORMATS:
        - 9R numbers typically follow format: 90510893(76)/9/01696 or 90510893(76)9/01696 (sometimes / is missing)
        - Gate pass numbers typically follow format: 90510893(76)/GP/01696 or 90510893(76)GP/01696 (sometimes / is missing)
        - Look for patterns like: numbers followed by (numbers) followed by /9/ or /GP/ or 9 or GP, then more numbers
        - Extract the complete number including all parts (e.g., "90510893(76)/9/01696" not just "01696")
        - If you see partial matches, extract what you can see clearly
        - These numbers are often in small print or corners of the document
        """
        
        return self._process_image_with_prompt(image_file, prompt)
    
    def process_nine_hour_document(self, image_file) -> Dict[str, Any]:
        """
        Process 9-Hour document and extract relevant data
        """
        prompt = """
        Analyze this 9-hour form document and extract the following information in JSON format:
        
        {
            "supplier_name": "Name of the supplier/sender (व्यापारी/vyapari in Hindi) (MUST be in English only)",
            "receiver_name": "Name of the receiver (क्रेता/kreta in Hindi) (MUST be in English only)",
            "product_name": "Product/commodity name (MUST be in English only - translate Hindi to English)",
            "rate": "Rate mentioned (numeric value only)",
            "total_amount": "Total amount (numeric value only)",
            "sender_mandi_license": "Supplier's mandi license number (व्यापारी का मंडी लाइसेंस)",
            "receiver_mandi_license": "Receiver's mandi license number (क्रेता का मंडी लाइसेंस)",
            "weight": "Weight mentioned (numeric value only)",
            "nine_hour_no": "Serial number/Kram Sankhya if mentioned",
            "confidence_score": "Your confidence in the extraction (0-100)"
        }
        
        CRITICAL INSTRUCTIONS:
        - ALL text fields MUST be in English only
        - If you see Hindi text, you MUST translate it to English
        - Common translations: "gehu" → "wheat", "chawal" → "rice", "makka" → "corn", "jowar" → "sorghum"
        - If the product is written in Hindi (e.g., "गेहूँ"), translate it to English (Wheat).
        - If both Hindi and English are present (e.g., wheat (गेहूँ)), keep only the English part (Wheat).
        - Use singular form (e.g., Wheat not Wheats).
        - Do not include extra words like "bags", "quintal", "kg" — only the commodity name.
        - Look for the product/commodity name in columns labeled as "Description", "Nirdirisht Krishi Utpadan Ka Vivran (निर्दिष्ट कृषि उत्पादन का विवरण)", "Krishi Utpadan Ka Naam (कृषि उत्पादन का नाम)", or "Maal Ka Vivaran (माल का विवरण)". 
        - Supplier names in Hindi must be translated to English
        - IMPORTANT: "sender_mandi_license" refers to the SUPPLIER's mandi license (व्यापारी का मंडी लाइसेंस)
        - Look for license numbers near supplier/sender information (व्यापारी/vyapari section)
        - Extract only the values, no additional text
        - For numeric fields, provide only numbers (no units)
        - If a field is not found, use empty string ""
        - If a numeric field is not found, use null
        - Do not guess or put random values if data is not clearly visible
        - Only extract document numbers if they are explicitly mentioned
        - Be very precise with license numbers
        
        WEIGHT AND RATE IDENTIFICATION GUIDELINES:
        - Rate will always be mostly 4-digit like 2650 (can be 3-4 digits)
        - Weight will most probably be 3-digit (like 450, 675) but can also be 4-digit (like 1250)
        - To verify: total_amount = rate × weight (use this formula to cross-check values)
        - Look for numbers that appear to represent weight/quantity in quintals
        - Focus on numbers that make sense as weight measurements and rates for agricultural commodities
        
        DOCUMENT NUMBER FORMATS:
        - 9R numbers typically follow format: 90510893(76)/9/01696 or 90510893(76)9/01696 (sometimes / is missing)
        - Look for patterns like: numbers followed by (numbers) followed by /9/ or 9, then more numbers
        - Extract the complete number including all parts (e.g., "90510893(76)/9/01696" not just "01696")
        - If you see partial matches, extract what you can see clearly
        - These numbers are often in small print or corners of the document
        """
        
        return self._process_image_with_prompt(image_file, prompt)
    
    def process_gate_pass_document(self, image_file) -> Dict[str, Any]:
        """
        Process Gate Pass document and extract relevant data
        """
        prompt = """
        Analyze this gate pass document and extract the following information in JSON format:
        
        {
            "supplier_name": "Name of the supplier/sender (व्यापारी/vyapari in Hindi) (MUST be in English only)",
            "receiver_name": "Name of the receiver (क्रेता/kreta in Hindi) (MUST be in English only)",
            "product_name": "Product/commodity name (MUST be in English only - translate Hindi to English)",
            "vehicle_number": "Vehicle registration number",
            "weight": "Weight mentioned (numeric value only)",
            "bag_count": "Number of bags (numeric value only)",
            "gate_pass_no": "Gate pass number if mentioned",
            "confidence_score": "Your confidence in the extraction (0-100)"
        }
        
        CRITICAL INSTRUCTIONS:
        - ALL text fields MUST be in English only
        - If you see Hindi text, you MUST translate it to English
        - Common translations: "gehu" → "wheat", "chawal" → "rice", "makka" → "corn", "jowar" → "sorghum"
        - If product name has both Hindi and English (e.g., "wheat(gehu)"), use only the English part
        - Supplier names in Hindi must be translated to English
        - Look for supplier information in the व्यापारी/vyapari section and receiver in क्रेता/kreta section
        - Extract only the values, no additional text
        - For numeric fields, provide only numbers (no units)
        - If a field is not found, use empty string ""
        - If a numeric field is not found, use null
        - Do not guess or put random values if data is not clearly visible
        - Only extract document numbers if they are explicitly mentioned
        - Be very precise with vehicle numbers
        
        WEIGHT IDENTIFICATION GUIDELINES:
        - Weight will most probably be 3-digit (like 450, 675) but can also be 4-digit (like 1250)
        - Look for numbers that appear to represent weight/quantity in quintals
        - Focus on numbers that make sense as weight measurements for agricultural commodities
        - search quantity/weight in columns like तौल, मात्रा, माप, Qty, वजन, etc.

        
        VEHICLE NUMBER FORMAT:
        - Vehicle numbers follow format: UP55A1396 (2 letters + 2 numbers + 1 letter + 4 numbers)
        - Examples: UP55A1396, UP12B5678, UP99X1234
        - If the vehicle number contains separators like / or - (e.g., UP76/K8096, UP76-K8096), remove them and return the cleaned format (UP76K8096).
        - Always output in uppercase.
        - Look for patterns starting with "UP" followed by numbers and letters
        - Extract the complete vehicle number exactly as written
        - Do not add spaces or modify the format
        
        DOCUMENT NUMBER FORMATS:
        - Gate pass numbers typically follow format: 90510893(76)/GP/01696 or 90510893(76)GP/01696 (sometimes / is missing)
        - Look for patterns like: numbers followed by (numbers) followed by /GP/ or GP, then more numbers
        - Extract the complete number including all parts (e.g., "90510893(76)/GP/01696" not just "01696")
        - If you see partial matches, extract what you can see clearly
        - These numbers are often in small print or corners of the document
        """
        
        return self._process_image_with_prompt(image_file, prompt)
    
    def process_anuyog_patra_document(self, image_file) -> Dict[str, Any]:
        """
        Process Anuyog Patra document and extract relevant data
        """
        prompt = """
        Analyze this Anuyog Patra document and extract the following information in JSON format:
        
        {
            "supplier_name": "Name of the supplier/sender (व्यापारी/vyapari in Hindi) (MUST be in English only)",
            "receiver_name": "Name of the receiver (क्रेता/kreta in Hindi) (MUST be in English only)",
            "anugya_patra_no": "Anugya Patra number/kramank",
            "product_name": "Product/commodity name (MUST be in English only - translate Hindi to English)",
            "total_weight": "Total weight mentioned (numeric value only)",
            "date_issued": "Date of issue (YYYY-MM-DD format)",
            "confidence_score": "Your confidence in the extraction (0-100)"
        }
        
        CRITICAL INSTRUCTIONS:
        - ALL text fields MUST be in English only
        - If you see Hindi text, you MUST translate it to English
        - Common translations: "gehu" → "wheat", "chawal" → "rice", "makka" → "corn", "jowar" → "sorghum"
        - If product name has both Hindi and English (e.g., "wheat(gehu)"), use only the English part
        - Supplier names in Hindi must be translated to English
        - Look for supplier information in the व्यापारी/vyapari section and receiver in क्रेता/kreta section
        - Extract only the values, no additional text
        - For numeric fields, provide only numbers (no units)
        - For date, use YYYY-MM-DD format
        - If a field is not found, use empty string ""
        - If a numeric field is not found, use null
        - Do not guess or put random values if data is not clearly visible
        """
        
        return self._process_image_with_prompt(image_file, prompt)
    
    def _process_image_with_prompt(self, image_file, prompt: str) -> Dict[str, Any]:
        """
        Internal method to process image with given prompt
        """
        try:
            # Prepare image for Gemini API
            if hasattr(image_file, 'read'):
                # Reset file pointer to beginning if it's a BytesIO object
                if hasattr(image_file, 'seek'):
                    image_file.seek(0)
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