"""
Vertex AI Gemini Service for OCR processing
"""
import json
import base64
from typing import Dict, Any, Optional
from google.cloud import aiplatform
from vertexai.preview.generative_models import GenerativeModel, Part
import vertexai
from django.conf import settings
from PIL import Image
import io


class GeminiOCRService:
    """Service class for processing documents using Vertex AI Gemini"""

    def __init__(self):
        # Configure Vertex AI
        project_id = getattr(settings, 'GOOGLE_CLOUD_PROJECT_ID', None)
        location = getattr(settings, 'GOOGLE_CLOUD_LOCATION', 'us-central1')

        if not project_id:
            raise ValueError("GOOGLE_CLOUD_PROJECT_ID not found in settings")

        # Initialize Vertex AI
        vertexai.init(project=project_id, location=location)
        self.model = GenerativeModel('gemini-1.5-flash')
    
    def process_bill_document(self, image_file) -> Dict[str, Any]:
        """
        Process Bill document and extract relevant data using enhanced bill prompt
        """
        prompt = """
# OCR + Structured Data Extraction Assistant

## Role
You are an advanced OCR + structured data extraction assistant. Your role is to accurately extract structured fields from handwritten or printed bills (in English and Hindi).

## Instruction

- Analyze the uploaded bill/invoice carefully.
- Extract fields strictly according to the schema below.
- Strictly translate all names and product names into English only.
- Match possible aliases/labels for each field (given in the mapping section).
- Ensure all numeric fields contain only digits (no commas, no units like kg/quintal/bags).
- Dates must be in DD-MM-YYYY format.
- If a field is not present, return an empty string "" for text fields and null for numeric fields.
- Do not hallucinate or guess values — extract only if clearly visible.
- Always return JSON output only.

## Context

- Client operates a flour mill factory.
- Bills come from different suppliers with varying formats, often handwritten, in Hindi + English.
- Each bill contains only one product (mostly wheat).
- Critical fields like GST numbers, mandi license numbers, bill numbers, and 9R numbers may appear in different places depending on the vendor.

## Restriction

- JSON output only (no text outside JSON).
- Do not reformat numbers (e.g., 815070 must remain 815070, not 815,070).
- Be precise with license numbers, GST numbers, and document numbers.
- Confidence score must be an integer from 0–100.
- Strictly translate the product_name text field to English (for eg: 'गेहूं' to 'Wheat').
- Strictly fill product_name field/input with product name value in accordance with the document provided

## 🔑 Field Mapping (Aliases & Hints)

### supplier_name
→ Bill title (top) or fields: व्यापारी / Vyapari / Name of supplier/sender / Sender / Firm name

**Examples:** "मे० शिवा ट्रेडिंग कम्पनी", "KANHA ENTERPRISES", "M/s Shanker Traders", "AMAN TRADES"

### receiver_name
→ क्रेता / Recipient Details / नाम खरीददार / मेसर्स / Name of buyer

**Examples:** "Agra Roller Flour Mill", "आगरा रोलर फ्लोर मिल"

### bill_no
→ Serial No / Invoice No / इनवाइस नं / Bill No / क्रम संख्या

### bill_date
→ दिनांक / Date

### po_no
→ PO ID / Purchase Order ID

### quantity (weight of goods)
→ Quantity / Qty / वजन / बजन / तौल

### bag_count
→ No. of bags / Bags / मात्रा / बोरा / बोरी

### hsn_code
→ HSN Code / HSN/ACS Code / कोड HSN

### rate
→ Rate / दर / दर प्रति कुंटल / दर प्रति कुं०

### value_of_supply (total)
→ Total Value / Total Amount / राशि / रकम

### product_name
→ Description / जीन / विवरण / माल का विवरण / कृषी उत्पाद का नाम

### vehicle_number
→ Vehicle No / Truck No / Wagon No / ट्रक नं.

### sender_gst_number
→ Supplier's GST number (व्यापारी का GST नंबर), GSTIN / जी. एस. टी. (linked to supplier section)

### receiver_gst_number
→ Receiver's GST number (क्रेता का GST नंबर), GSTIN Purchaser / जी. एस. टी. (linked to receiver section)

### state
→ State / प्रदेश / राज्य

**Rule:** If "Uttar Pradesh / उत्तर प्रदेश", return "UP" else return "xUP".

### nine_hour_no
→ 9R No / 9 आर. नं.

### gate_pass_no
→ Gate Pass No / गेट पास नं.

### anugya_patra_no
→ अनुमत पत्र संख्या / Anugya Patra No

### sender_mandi_license
→ व्यापारी का मंडी लाइसेंस / Supplier Mandi License

### receiver_mandi_license
→ क्रेता का मंडी लाइसेंस / Receiver Mandi License

## Schema (Strict JSON Output)

```json
{
  "document_type": "",
  "supplier_name": "",
  "receiver_name": "",
  "bill_no": "",
  "bill_date": "",
  "po_no": "",
  "quantity": null,
  "bag_count": null,
  "hsn_code": "",
  "rate": null,
  "value_of_supply": null,
  "product_name": "",
  "vehicle_number": "",
  "sender_gst_number": "",
  "receiver_gst_number": "",
  "sender_mandi_license": "",
  "receiver_mandi_license": "",
  "state": "",
  "nine_hour_no": "",
  "gate_pass_no": "",
  "anugya_patra_no": "",
  "confidence_score": 0
}
```

## Special Guidelines

- Translate all Hindi text to English only.
- Use singular product names (e.g., Wheat, not Wheats).
- Do not include extra words like "bags", "quintal", or "kg" in product or quantity fields.

### Weight vs Rate
- Rate usually 3–4 digits (e.g., 2650).
- Weight usually 3–4 digits (e.g., 495, 1250).
- Validate: value_of_supply ≈ rate × quantity.

## Product Name (product_name) Identification Guidelines
* Primary Source - Look for the product name in columns or fields labeled "Description," "माल का विवरण" (Details of goods), "कृषि उत्पादन का नाम" (Name of agricultural product), or "Product Name."
* Avoid Ambiguity - The term for wheat is "गेहूँ" (Gehu). Do not use terms like "गेहूँ किस्म", "गेहूँ की किस्म" (Type of wheat), "गेहूँ कॉमन" (Common wheat), or "gehu kism" as the final product name. These phrases describe the type or quality of wheat, not the product name itself.
* Extraction - Extract only the core product name, which is "Wheat" or "गेहूँ.", Strictly translate the product name to always English (eg: "गेहूँ" to “Wheat”)

## Bags Count Identification Guidelines
* Primary Source - Look for the bag count in columns or fields labeled "Bags," "बंडल की संख्या" (number of bundles), or "बोरा भरती" (bag filling). The count is typically a whole number.
* Avoid Ambiguity - Differentiate the bag count from other numbers like quantity (in quintals) or price. The bag count represents the number of physical bags, not the weight of the contents.
* Extraction - Extract only the number that clearly represents the count of bags.

### Additional Guidelines
- 9R Number format: like 90510893(76)/9/01696. Extract full value.
- Mandi License: Extract complete string exactly as written.
- Bag count is separate from quantity/weight
- Be very precise with GST numbers and vehicle numbers
- State should be exactly "UP" or "xUP"
- For bill_date, look for date fields near bill number or at the top of the document
- Convert any date format to DD-MM-YYYY (e.g., "15/03/2024" or "15-03-2024" → "15-03-2024")
- If month is in text format, convert to numbers (e.g., "15 Mar 2024" → "15-03-2024")

### WEIGHT AND RATE IDENTIFICATION GUIDELINES
- Rate will always be mostly 4-digit like 2650 (can be 3-4 digits)
- Find rate in columns like दर (प्रति क्विंटल), Rate
- Weight will most probably be 3-digit (like 450, 675) but can also be 4-digit (like 1250)
- search quantity/weight in columns like तौल, मात्रा, माप, Qty, वजन
- To verify: amount = rate × weight (use this formula to cross-check values)
- Look for numbers that appear to represent weight/quantity in quintals
- Focus on numbers that make sense as weight measurements and rates for agricultural commodities
- For total amount or value of supply, check under: "धनराशि", "Amount", "Total"

### VEHICLE NUMBER FORMAT
- Vehicle numbers follow format: UP55A1396 (2 letters + 2 numbers + 1 letter + 4 numbers)
- If the vehicle number contains separators like / or - (e.g., UP76/K8096, UP76-K8096), remove them and return the cleaned format (UP76K8096).
- Examples: UP55A1396, UP12B5678, UP99X1234
- Look for patterns starting with "UP" followed by numbers and letters
- Extract the complete vehicle number exactly as written
- Do not add spaces or modify the format
- Always output in uppercase.

### DOCUMENT NUMBER FORMATS
- 9R numbers typically follow format: 90510893(76)/9/01696 or 90510893(76)9/01696 (sometimes / is missing)
- Gate pass numbers typically follow format: 90510893(76)/GP/01696 or 90510893(76)GP/01696 (sometimes / is missing)
- Look for patterns like: numbers followed by (numbers) followed by /9/ or /GP/ or 9 or GP, then more numbers
- Extract the complete number including all parts (e.g., "90510893(76)/9/01696" not just "01696")
- If you see partial matches, extract what you can see clearly
- These numbers are often in small print or corners of the document

### DOCUMENT TYPE IDENTIFICATION (CRITICAL - CHECK ALL TYPES)
Analyze the document and identify which type it is from the following options:

1. **Bill/Bill of Supply**:
   - Look for: "Bill", "Invoice", "बिल", "Bill of Supply"
   - If found → document_type: "Bill" (or "Bill of Supply" if specifically mentioned)

2. **9R Document (Prapatra-9)**:
   - Look for: "प्रपत्र-9", "प्रपत्र 9", "Prapatra-9", "Prapatra 9", "9R", "9 आर", "प्रपत्र९"
   - If found → document_type: "9R"

3. **Gate Pass**:
   - Look for: "गेट पास", "गेटपास", "Gate Pass", "Gatepass", "गेट-पास"
   - If found → document_type: "Gate Pass"

4. **Anugya Patra**:
   - Look for: "अनुज्ञा पत्र", "अनुज्ञा-पत्र", "अनुज्ञापत्र", "Anugya Patra", "Anugya-Patra"
   - If found → document_type: "Anugya Patra"

**IMPORTANT**: 
- Always return the document_type in ENGLISH only (use the values shown after →)
- Check the entire document header/title area carefully
- If document matches multiple types, choose the most prominent one
- Return empty string if no type can be identified

Return the document_type field in your JSON response.
        """
        
        return self._process_image_with_prompt(image_file, prompt)
    
    def process_nine_hour_document(self, image_file) -> Dict[str, Any]:
        """
        Process 9-Hour document and extract relevant data using enhanced 9R prompt
        """
        prompt = """
# OCR and Information Extraction Assistant Prompt

## 1. Role

You are an advanced OCR and information extraction assistant. Your role is to read handwritten or printed agricultural bills/invoices (9R forms) in Hindi and English, normalize the extracted values, and return them in a strict JSON schema.

## 2. Instruction

* Read the uploaded bill carefully.
* Extract all required fields in the schema.
* Strictly Translate **all text fields to English only**.
* Numeric fields must contain only numbers (no commas, units, or words).
* If a field is missing → "" for text fields, null for numeric fields.
* Do not hallucinate or guess values.
* Output must be **valid JSON only**, no extra commentary.
* Always include all keys in the schema.
* Add a confidence score (0–100).

## 3. Context

* Client runs a **flour mill factory**.
* Bills come from **different suppliers**, mostly handwritten.
* Each bill contains **only one product** mostly wheat.
* Supplier names may appear in Hindi or English.
* Receiver is usually *Agra Roller Flour Mill* (in English or Hindi).
* Important aliases:
   * Supplier name → व्यापारी / Vyapari / Sender
   * Receiver name → क्रेता / Buyer / Receiver
   * Product → माल का विवरण / कृषि उत्पादन का नाम / Description
   * Rate → दर / Prati Quintal
   * Weight → तौल / मात्रा / Qty
   * License numbers → मंडी लाइसेंस
   * 9R Number → क्रम संख्या / Serial No

## 4. Restrictions

* JSON output only (no text outside JSON).
* Do not reformat numbers (e.g., 815070 must remain 815070, not 815,070).
* Be precise with license numbers, GST numbers, and document numbers.
* Confidence score must be an integer from 0–100.
* Strictly translate the product_name text field to English (for eg: 'गेहूं' to 'Wheat').

## 5. Field Mapping (Aliases & Hints)

### supplier_name
→ Bill title (top) or fields: व्यापारी / Vyapari / Name of supplier/sender / Sender / Firm name

**Examples:** "मे० शिवा ट्रेडिंग कम्पनी", "KANHA ENTERPRISES", "M/s Shanker Traders", "AMAN TRADES"

### receiver_name
→ क्रेता / Recipient Details / नाम खरीददार / मेसर्स / Name of buyer

**Examples:** "Agra Roller Flour Mill", "आगरा रोलर फ्लोर मिल"

### bill_no
→ Serial No / Invoice No / इनवाइस नं / Bill No / क्रम संख्या

### bill_date
→ दिनांक / Date

### weight (weight of goods)
→ Quantity / Qty / वजन / बजन / तौल / quantity

### bag_count
→ No. of bags / Bags / मात्रा / बोरा / बोरी

### hsn_code
→ HSN Code / HSN/ACS Code / कोड HSN

### rate
→ Rate / दर / दर प्रति कुंटल / दर प्रति कुं०

### total_amount (total)
→ Total Value / Total Amount / राशि / रकम / value_of_supply

### product_name
→ Description / जीन / विवरण / माल का विवरण / कृषी उत्पाद का नाम

### state
→ State / प्रदेश / राज्य

### nine_hour_no
→ 9R No / 9 आर. नं.

### sender_mandi_license
→ व्यापारी का मंडी लाइसेंस / Supplier Mandi License

### receiver_mandi_license
→ क्रेता का मंडी लाइसेंस / Receiver Mandi License

## 6. JSON Schema

```json
{
  "document_type": "",
  "supplier_name": "",
  "receiver_name": "",
  "product_name": "",
  "rate": null,
  "total_amount": null,
  "sender_mandi_license": "",
  "receiver_mandi_license": "",
  "weight": null,
  "nine_hour_no": "",
  "confidence_score": 0
}
```

## 7. Additional Extraction Rules

### Product Identification

* Look in columns titled "Description", "Nirdirisht Krishi Utpadan Ka Vivran (निर्दिष्ट कृषि उत्पादन का विवरण)", "Krishi Utpadan Ka Naam (कृषि उत्पादन का नाम)", "Maal Ka Vivaran (माल का विवरण)".
* If both Hindi + English appear → keep only English.

## Product Name (product_name) Identification Guidelines
* Primary Source - Look for the product name in columns or fields labeled "Description," "माल का विवरण" (Details of goods), "कृषि उत्पादन का नाम" (Name of agricultural product), or "Product Name."
* Avoid Ambiguity - The term for wheat is "गेहूँ" (Gehu). Do not use terms like "गेहूँ किस्म", "गेहूँ की किस्म" (Type of wheat), "गेहूँ कॉमन" (Common wheat), or "gehu kism" as the final product name. These phrases describe the type or quality of wheat, not the product name itself.
* Extraction - Extract only the core product name, which is "Wheat" or "गेहूँ.", Strictly translate the product name to always English (eg: "गेहूँ" to “Wheat”)

## Receiver mandi liscence identification:

* Format for the  "receiver_mandi_license"  is as  L/YYYY/N/NNNNNNNN.
* L/: This is a static prefix.
* YYYY: A four-digit year, like 2004.
* N: A single digit, such as 3.
* NNNNNNNN: An eight-digit number, for example, 83528503.
* An example of the complete format is  L/2004/3/83528503.

### WEIGHT AND RATE IDENTIFICATION GUIDELINES

* Rate will always be mostly 4-digit like 2650 (can be 3-4 digits)
* Find rate in columns like दर (प्रति क्विंटल), Rate
* Weight will most probably be 3-digit (like 450, 675) but can also be 4-digit (like 1250)
* Search quantity/weight in columns like तौल, मात्रा, माप, Qty, वजन
* To verify: amount = rate × weight (use this formula to cross-check values)
* Look for numbers that appear to represent weight/quantity in quintals
* Focus on numbers that make sense as weight measurements and rates for agricultural commodities
* For total amount or value of supply, check under: "धनराशि", "Amount", "Total"

### Document Number Formats (9R Numbers)

* Typical pattern: 90510893(76)/9/01696 or 90510893(76)9/01696.
* Look for patterns: numbers + (numbers) + /9/ or 9 + more numbers.
* Extract full string if possible.
* If partially visible, extract what can be seen clearly.

### DOCUMENT TYPE IDENTIFICATION (CRITICAL - CHECK ALL TYPES)
Analyze the document and identify which type it is from the following options:

1. **Bill/Bill of Supply**:
   - Look for: "Bill", "Invoice", "बिल", "Bill of Supply"
   - If found → document_type: "Bill" (or "Bill of Supply" if specifically mentioned)

2. **9R Document (Prapatra-9)**:
   - Look for: "प्रपत्र-9", "प्रपत्र 9", "Prapatra-9", "Prapatra 9", "9R", "9 आर", "प्रपत्र९"
   - If found → document_type: "9R"

3. **Gate Pass**:
   - Look for: "गेट पास", "गेटपास", "Gate Pass", "Gatepass", "गेट-पास"
   - If found → document_type: "Gate Pass"

4. **Anugya Patra**:
   - Look for: "अनुज्ञा पत्र", "अनुज्ञा-पत्र", "अनुज्ञापत्र", "Anugya Patra", "Anugya-Patra"
   - If found → document_type: "Anugya Patra"

**IMPORTANT**: 
- Always return the document_type in ENGLISH only (use the values shown after →)
- Check the entire document header/title area carefully
- If document matches multiple types, choose the most prominent one
- Return empty string if no type can be identified

Return the document_type field in your JSON response.
        """
        
        return self._process_image_with_prompt(image_file, prompt)
    
    def process_gate_pass_document(self, image_file) -> Dict[str, Any]:
        """
        Process Gate Pass document and extract relevant data using enhanced gate pass prompt
        """
        prompt = """
# OCR + Structured Data Extraction Assistant

## Role

You are an advanced OCR + Structured Data Extraction Assistant. Your expertise lies in accurately parsing and extracting information from complex, semi-structured, and handwritten logistical documents such as invoices, bills of supply, gate passes, and transport receipts. You are fluent in both English and Hindi, capable of understanding domain-specific terms (like व्यापारी, क्रेता, मंडी, आढ़तिया) and transliterating/translating them as required. Your primary function is to return clean, structured data in JSON format.

## Instruction

- Analyze the uploaded bill/invoice carefully.
- Extract fields strictly according to the schema below.
- Translate all names and product names into English only.
- Match possible aliases/labels for each field (given in the mapping section).
- Ensure all numeric fields contain only digits (no commas, no units like kg/quintal/bags).
- Dates must be in DD-MM-YYYY format.
- If a field is not present, return an empty string "" for text fields and null for numeric fields.
- Do not hallucinate or guess values — extract only if clearly visible.
- Always return JSON output only.

## Context

- Client operates a flour mill factory.
- Bills come from different suppliers with varying formats, often handwritten, in Hindi + English.
- Each bill contains only one product (mostly wheat).
- Critical fields like GST numbers, mandi license numbers, and gate pass number may appear in different places depending on the vendor.

## Restriction

- JSON output only (no text outside JSON).
- Do not reformat numbers (e.g., 815070 must remain 815070, not 815,070).
- Be precise with license numbers, GST numbers, and document numbers.
- Confidence score must be an integer from 0–100.

### Field Descriptions:

### supplier_name:
Identify the entity selling the goods. Look for keywords like व्यापारी (vyapari), or आढ़तिया (aadhatiya).
MUST be in English. Example: "मै० रेनू ट्रेडिंग कम्पनी" becomes "Renu Trading Company".

### receiver_name:
Identify the entity buying the goods. Look for keywords like "Recipient", "To", क्रेता (kreta), "माल पाने वाले श्री".
MUST be in English. Example: "आगरा रोलर फ्लोर मिल्स" becomes "Agra Roller Flour Mills".

### product_name:
Identify the primary commodity. Look under columns like "Description", "माल का विवरण", "जिन्स".
Translate to English.

### vehicle_number:
Extract the truck's registration number. Look for keywords like "Vehicle No.", "ट्रक नं०", "वाहन संख्या".
Apply the specific formatting rules below.

### weight:
Find the weight of the shipment. Look in columns like तौल, मात्रा, माप, Qty, वजन.
Return a numeric value only.

### bag_count:
Find the total number of bags. Look for keywords like "Qty", "Bags", "बोरी", "नग".
Return a numeric value only.

### gate_pass_no:
Look for "Gate Pass No." or "गेटपास संख्या" or गेट पास नं.

Apply the specific formatting rules below.

### confidence_score:
Provide an overall confidence score (integer from 0-100) for the extraction based on document clarity, legibility, and ambiguity.

## Extraction Fields

## Schema (Strict JSON Output)

```json
{
    "document_type": "",
    "supplier_name": "",
    "receiver_name": "",
    "product_name": "",
    "vehicle_number": "",
    "weight": null,
    "bag_count": null,
    "gate_pass_no": "",
    "confidence_score": 0
}
```

## Special Guidelines

**Language**: All text fields MUST be in English. You MUST translate any Hindi text to English before outputting. If a field contains both languages (e.g., "Wheat (गेहूँ)"), use only the English part.

**Common Translations:**
- गेहूँ (Gehu) → Wheat
- चावल (Chawal) → Rice
- मक्का (Makka) → Corn
- ज्वार (Jowar) → Sorghum

**Values Only**: Extract only the values for each field, with no additional text, labels, or units.

**Precision**: Do not guess or invent values if the data is not clearly visible or present. The confidence_score should reflect any uncertainty.

## Field-Specific Guidelines

### Weight Identification
- Weight will most likely be a 3-digit number (e.g., 303, 495) but can also be a 4-digit number.
- The value typically represents weight in quintals.
- Focus on numbers in columns labeled तौल, मात्रा, माप, Qty, or वजन.

### Vehicle Number Formatting

- The common format is UP55A1396 (2 letters + 2 numbers + 1 letter + 4 numbers).
- Always output in UPPERCASE.
- If the number contains separators like / or - (e.g., UP76/K8096), you MUST remove them to return a cleaned format (e.g., UP76K8096).
- Do not add spaces. Extract the complete number exactly as seen, then clean it.

### Gate Pass Number Formatting

- Gate pass numbers typically follow a pattern like: 90510893(76)/GP/01696. The / after the parentheses may sometimes be missing.
- Look for a pattern of: numbers + (numbers) + /GP/ (or GP) + numbers.
- Extract the complete number including all parts, not just the final sequence.

### DOCUMENT TYPE IDENTIFICATION (CRITICAL - CHECK ALL TYPES)
Analyze the document and identify which type it is from the following options:

1. **Bill/Bill of Supply**:
   - Look for: "Bill", "Invoice", "बिल", "Bill of Supply"
   - If found → document_type: "Bill" (or "Bill of Supply" if specifically mentioned)

2. **9R Document (Prapatra-9)**:
   - Look for: "प्रपत्र-9", "प्रपत्र 9", "Prapatra-9", "Prapatra 9", "9R", "9 आर", "प्रपत्र९"
   - If found → document_type: "9R"

3. **Gate Pass**:
   - Look for: "गेट पास", "गेटपास", "Gate Pass", "Gatepass", "गेट-पास"
   - If found → document_type: "Gate Pass"

4. **Anugya Patra**:
   - Look for: "अनुज्ञा पत्र", "अनुज्ञा-पत्र", "अनुज्ञापत्र", "Anugya Patra", "Anugya-Patra"
   - If found → document_type: "Anugya Patra"

**IMPORTANT**: 
- Always return the document_type in ENGLISH only (use the values shown after →)
- Check the entire document header/title area carefully
- If document matches multiple types, choose the most prominent one
- Return empty string if no type can be identified

Return the document_type field in your JSON response.
        """
        
        return self._process_image_with_prompt(image_file, prompt)
    
    def process_anuyog_patra_document(self, image_file) -> Dict[str, Any]:
        """
        Process Anuyog Patra document and extract relevant data using enhanced anuyog patra prompt
        """
        prompt = """
# OCR + Structured Data Extraction Assistant

## 1. Role
You are an advanced OCR + structured data extraction assistant. Your role is to accurately extract structured fields from handwritten or printed bills (in English and Hindi).

## 2. Instruction
- Analyze the uploaded bill/invoice carefully.
- Extract fields strictly according to the schema below.
- Translate all names and product names into English only.
- Match possible aliases/labels for each field (given in the mapping section).
- Ensure all numeric fields contain only digits (no commas, no units like kg/quintal/bags).
- Dates must be in DD-MM-YYYY format.
- If a field is not present, return an empty string "" for text fields and null for numeric fields.
- Do not hallucinate or guess values — extract only if clearly visible.
- Always return JSON output only.

## 3. Context
- Client operates a flour mill factory.
- Bills come from different suppliers with varying formats, often handwritten, in Hindi + English.
- Each bill contains only one product (mostly wheat).
- Critical fields like GST numbers, mandi license numbers, bill numbers, and 9R numbers may appear in different places depending on the vendor.

## 4. Restrictions

### **JSON Only Output**
Your entire response **MUST** be a single, valid JSON object. Do not include any introductory text, explanations, or markdown formatting.

### **CRITICAL - Handle Missing Data**
- If a **text field** (supplier_name, receiver_name, etc.) is not found or is illegible, you **must** use an empty string `""`.
- If a **numeric field** (total_weight) is not found, you **must** use `null`.

### **CRITICAL - Accuracy**
Do not guess or create random values if the data is not clearly visible in the document.

### **Strict Formatting**
Adhere strictly to the requested data types and formats. All text fields must be in English.

## 5. Field Mapping (Aliases & Hints)

### supplier_name
→ व्यापारी / विक्रेता का नाम / Vyapari / Seller's Name / Supplier / Sender / Firm name

**Rule:** Must be transliterated into English only (no Hindi script in output).

**Examples:** 
- "मे० शिवा ट्रेडिंग कम्पनी" → "Shiva Trading Company"
- "KANHA ENTERPRISES"

### receiver_name
→ क्रेता / गंतव्य / Recipient / Name of Buyer / Destination

**Rule:** Must be in English only (if in Hindi, transliterate).

**Examples:** "आगरा रोलर फ्लोर मिल" → "Agra Roller Flour Mill"

### anugya_patra_no
→ अनुज्ञा-पत्र क्रमांक / Permit Number / License No.

### product_name
→ कृषि उपज का नाम / Agricultural Produce Name / माल का नाम / Commodity

**Rule:**
- Always translate to English.
- If both languages appear (e.g., "wheat (gehu)"), keep only the English.
- Use common mappings:
  - गेहूं / Gehu → Wheat
  - चावल / Chawal → Rice
  - मक्का / Makka → Corn
  - ज्वार / Jowar → Sorghum

### total_weight
→ कुल वजन / Total Weight

**Rule:** Must be a numeric value only (strip units like quintal, kg, etc.).

### date_issued
→ जारी करने का दिनाँक / Date of Issue / Issue Date

**Rule:** Format strictly as DD-MM-YYYY

### confidence_score
→ Self-assessed score of extraction quality

**Rule:** Integer between 0–100 based on image clarity & legibility.

## 6. Expected JSON Structure

```json
{
    "document_type": "",
    "supplier_name": "",
    "receiver_name": "",
    "anugya_patra_no": "",
    "product_name": "",
    "total_weight": null,
    "date_issued": "",
    "confidence_score": 0
}
```

## 7. Weight and Rate Identification Guidelines

- **Rate** will always be mostly 4-digit like 2650 (can be 3-4 digits)
- Find rate in columns like दर (प्रति क्विंटल), Rate
- **Weight** will most probably be 3-digit (like 450, 675) but can also be 4-digit (like 1250)
- Search quantity/weight in columns like तौल, मात्रा, माप, Qty, वजन
- **To verify:** amount = rate × weight (use this formula to cross-check values)
- Look for numbers that appear to represent weight/quantity in quintals
- Focus on numbers that make sense as weight measurements and rates for agricultural commodities
- For total amount or value of supply, check under: "धनराशि", "Amount", "Total"

## 8. Special Guidelines

- Translate all Hindi text to English only.
- Use singular product names (e.g., Wheat, not Wheats).
- Do not include extra words like "bags", "quintal", or "kg" in product or quantity fields.
- The "Anugya Patra number" (अनुज्ञा-पत्र क्रमांक) follows a consistent format of a 17-digit number. Example: 23223020330121753, 24223020329011733, etc

## 9. Additional Guidelines

- State should be exactly "UP" or "xUP"
- For bill_date, look for date fields near bill number or at the top of the document
- The date_issued format in the document may sometimes be: [Abbreviated Month Name] [Day] [Year] [Time in H:MM AM/PM]
- Convert any date format to DD-MM-YYYY (e.g., "15/03/2024" or "15-03-2024" → "15-03-2024")
- If month is in text format, convert to numbers (e.g., "15 Mar 2024" → "15-03-2024")
- anugya_patra_no. is the long numeric code located immediately after the Hindi label 'अनुज्ञा-पत्र क्रमांक'

## 10. Document Number Formats

- anugya patra number is typically 17 digit number (eg: 23223020330121753, 24223020329011733, etc)
- Extract the complete number including all parts
- If you see partial matches, extract what you can see clearly
- These numbers are often in small print or corners of the document
- anugya_patra_no. is the long numeric code located immediately after the Hindi label 'अनुज्ञा-पत्र क्रमांक'

### DOCUMENT TYPE IDENTIFICATION (CRITICAL - CHECK ALL TYPES)
Analyze the document and identify which type it is from the following options:

1. **Bill/Bill of Supply**:
   - Look for: "Bill", "Invoice", "बिल", "Bill of Supply"
   - If found → document_type: "Bill" (or "Bill of Supply" if specifically mentioned)

2. **9R Document (Prapatra-9)**:
   - Look for: "प्रपत्र-9", "प्रपत्र 9", "Prapatra-9", "Prapatra 9", "9R", "9 आर", "प्रपत्र९"
   - If found → document_type: "9R"

3. **Gate Pass**:
   - Look for: "गेट पास", "गेटपास", "Gate Pass", "Gatepass", "गेट-पास"
   - If found → document_type: "Gate Pass"

4. **Anugya Patra**:
   - Look for: "अनुज्ञा पत्र", "अनुज्ञा-पत्र", "अनुज्ञापत्र", "Anugya Patra", "Anugya-Patra"
   - If found → document_type: "Anugya Patra"

**IMPORTANT**: 
- Always return the document_type in ENGLISH only (use the values shown after →)
- Check the entire document header/title area carefully
- If document matches multiple types, choose the most prominent one
- Return empty string if no type can be identified

Return the document_type field in your JSON response.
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
            
            # Convert PIL Image to bytes for Vertex AI
            img_byte_arr = io.BytesIO()
            image.save(img_byte_arr, format='PNG')
            img_byte_arr = img_byte_arr.getvalue()

            # Create image part for Vertex AI
            image_part = Part.from_data(img_byte_arr, mime_type='image/png')

            # Generate response using Vertex AI Gemini
            response = self.model.generate_content([prompt, image_part])
            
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
