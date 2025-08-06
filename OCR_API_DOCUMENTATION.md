# 📄 Agra Rollers OCR API Documentation

## Overview
Complete OCR (Optical Character Recognition) API documentation for document processing using Google Gemini AI.

**Base URL**: `http://localhost:8000/api/v1/`

**Authentication**: JWT Bearer Token required for all endpoints
```
Authorization: Bearer <access_token>
```

---

## Prerequisites

### 🔑 Google Gemini API Key
1. Visit: https://makersuite.google.com/app/apikey
2. Create a new API key
3. Add to your `.env` file:
   ```env
   GEMINI_API_KEY=your_google_gemini_api_key_here
   ```

### 📁 Media Files Setup
OCR endpoints handle file uploads. Ensure media files are configured:
```python
# In settings.py
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
```

---

## 📄 Document Scanning Endpoints

### 1. Scan Bill Document
**POST** `/ocr/scan-bill/`

Processes bill/invoice documents and extracts business-relevant data according to your PRD requirements.

#### Request Format
**Content-Type**: `multipart/form-data`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `document_type` | string | Yes | Must be "BILL" |
| `image` | file | Yes | Image file (JPEG, PNG, TIFF, BMP) max 10MB |

#### Example Request (PowerShell)
```powershell
$headers = @{ "Authorization" = "Bearer $token" }
$body = @{
    document_type = "BILL"
    image = Get-Item "path/to/bill.jpg"
}
$response = Invoke-RestMethod -Uri "$baseUrl/ocr/scan-bill/" -Method POST -Headers $headers -Form $body
```

#### Response Format
```json
{
    "success": true,
    "message": "Bill processed successfully",
    "data": {
        "scan_id": "123e4567-e89b-12d3-a456-426614174000",
        "document_type": "BILL",
        "status": "COMPLETED",
        "confidence_score": 92.5,
        "processing_time": 3.45,
        "validation_required": false,
        "extracted_data": {
            "supplier_name": "ABC Grains Pvt Ltd",
            "receiver_name": "Agra Rollers",
            "quantity": 100.50,
            "bag_count": 50,
            "hsn_code": "1001",
            "rate": 25.75,
            "value_of_supply": 2587.88,
            "product_name": "Wheat Grade A",
            "vehicle_number": "UP32AB1234",
            "sender_gst_number": "01ABCDE1234F1Z5",
            "receiver_gst_number": "09XYZAB1234C1D6",
            "state": "UP",
            "scanned_weight": 100.50,
            "confidence_score": 92.5
        },
        "detailed_results": {
            "document_scan": {
                "scan_id": "123e4567-e89b-12d3-a456-426614174000",
                "document_type": "BILL",
                "status": "COMPLETED",
                "confidence_score": 92.5,
                "created_at": "2025-08-06T16:30:00+05:30"
            },
            "supplier_name": "ABC Grains Pvt Ltd",
            "receiver_name": "Agra Rollers",
            "quantity": "100.50",
            "bag_count": 50,
            "hsn_code": "1001",
            "rate": "25.75",
            "value_of_supply": "2587.88",
            "product_name": "Wheat Grade A",
            "vehicle_number": "UP32AB1234",
            "sender_gst_number": "01ABCDE1234F1Z5",
            "receiver_gst_number": "09XYZAB1234C1D6",
            "state": "UP",
            "scanned_weight": "100.50"
        }
    }
}
```

### 2. Scan 9-Hour Document
**POST** `/ocr/scan-nine-hour/`

Processes 9-hour forms and extracts relevant business data.

#### Request Format
**Content-Type**: `multipart/form-data`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `document_type` | string | Yes | Must be "NINE_HOUR" |
| `image` | file | Yes | Image file (JPEG, PNG, TIFF, BMP) max 10MB |

#### Response Format
```json
{
    "success": true,
    "message": "9-Hour document processed successfully",
    "data": {
        "scan_id": "456e7890-e89b-12d3-a456-426614174000",
        "document_type": "NINE_HOUR",
        "status": "COMPLETED",
        "confidence_score": 88.3,
        "processing_time": 2.87,
        "validation_required": false,
        "extracted_data": {
            "supplier_name": "ABC Grains Pvt Ltd",
            "receiver_name": "Agra Rollers",
            "rate": 25.75,
            "total_amount": 2587.88,
            "sender_mandi_license": "ML001ABC",
            "receiver_mandi_license": "ML002XYZ",
            "weight": 100.50,
            "confidence_score": 88.3
        },
        "detailed_results": {
            // Similar structure as bill scan
        }
    }
}
```

### 3. Scan Gate Pass Document
**POST** `/ocr/scan-gate-pass/`

Processes gate pass documents and extracts relevant data.

#### Request Format
**Content-Type**: `multipart/form-data`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `document_type` | string | Yes | Must be "GATE_PASS" |
| `image` | file | Yes | Image file (JPEG, PNG, TIFF, BMP) max 10MB |

#### Response Format
```json
{
    "success": true,
    "message": "Gate Pass processed successfully",
    "data": {
        "scan_id": "789e0123-e89b-12d3-a456-426614174000",
        "document_type": "GATE_PASS",
        "status": "COMPLETED",
        "confidence_score": 90.7,
        "processing_time": 3.12,
        "validation_required": false,
        "extracted_data": {
            "supplier_name": "ABC Grains Pvt Ltd",
            "receiver_name": "Agra Rollers",
            "rate": 25.75,
            "total_amount": 2587.88,
            "product_name": "Wheat Grade A",
            "vehicle_number": "UP32AB1234",
            "weight": 100.50,
            "bag_count": 50,
            "confidence_score": 90.7
        }
    }
}
```

### 4. Scan Anuyog Patra Document
**POST** `/ocr/scan-anuyog-patra/`

Processes Anuyog Patra documents for out-of-state transactions.

#### Request Format
**Content-Type**: `multipart/form-data`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `document_type` | string | Yes | Must be "ANUYOG_PATRA" |
| `image` | file | Yes | Image file (JPEG, PNG, TIFF, BMP) max 10MB |

#### Response Format
```json
{
    "success": true,
    "message": "Anuyog Patra processed successfully",
    "data": {
        "scan_id": "abc12345-e89b-12d3-a456-426614174000",
        "document_type": "ANUYOG_PATRA",
        "status": "COMPLETED",
        "confidence_score": 85.2,
        "processing_time": 2.95,
        "validation_required": true,
        "extracted_data": {
            "supplier_name": "XYZ Trading Co",
            "receiver_name": "Agra Rollers",
            "reference_number": "AP001/2025",
            "date_issued": "2025-08-01",
            "additional_data": {
                "issuing_authority": "District Magistrate",
                "validity": "2025-08-15"
            },
            "confidence_score": 85.2
        }
    }
}
```

---

## 📋 Document Management Endpoints

### 5. List Document Scans
**GET** `/ocr/`

Get list of all document scans with filtering options.

#### Query Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `document_type` | string | Filter by document type |
| `status` | string | Filter by processing status |
| `search` | string | Search in extracted data |
| `ordering` | string | Sort by field (-created_at, confidence_score) |
| `page` | integer | Page number for pagination |

#### Response Format
```json
{
    "success": true,
    "data": {
        "count": 25,
        "next": "http://localhost:8000/api/v1/ocr/?page=2",
        "previous": null,
        "results": [
            {
                "scan_id": "123e4567-e89b-12d3-a456-426614174000",
                "document_type": "BILL",
                "status": "COMPLETED",
                "confidence_score": 92.5,
                "extracted_data": {
                    "supplier_name": "ABC Grains Pvt Ltd",
                    "total_amount": 2587.88
                },
                "created_at": "2025-08-06T16:30:00+05:30",
                "processing_completed_at": "2025-08-06T16:30:03+05:30"
            }
        ]
    }
}
```

### 6. Get Document Details
**GET** `/ocr/{scan_id}/`

Get detailed information about a specific document scan.

#### Response Format
```json
{
    "success": true,
    "data": {
        "scan_id": "123e4567-e89b-12d3-a456-426614174000",
        "document_type": "BILL",
        "status": "COMPLETED",
        "confidence_score": 92.5,
        "extracted_data": {
            // Full extracted data
        },
        "is_validated": true,
        "validated_by": "Admin User",
        "validated_at": "2025-08-06T16:35:00+05:30",
        "processing_started_at": "2025-08-06T16:30:00+05:30",
        "processing_completed_at": "2025-08-06T16:30:03+05:30",
        "created_at": "2025-08-06T16:30:00+05:30"
    }
}
```

### 7. Get Processing Status
**GET** `/ocr/{scan_id}/status/`

Check the processing status of a document scan.

#### Response Format
```json
{
    "success": true,
    "data": {
        "scan_id": "123e4567-e89b-12d3-a456-426614174000",
        "status": "COMPLETED",
        "progress_percentage": 100,
        "confidence_score": 92.5,
        "processing_started_at": "2025-08-06T16:30:00+05:30",
        "processing_completed_at": "2025-08-06T16:30:03+05:30",
        "validation_errors": [],
        "estimated_completion": null
    }
}
```

---

## ✅ Document Validation Endpoints

### 8. Validate Document Data
**POST** `/ocr/{scan_id}/validate/`

Validate and approve extracted document data.

#### Request Format
```json
{
    "scan_id": "123e4567-e89b-12d3-a456-426614174000",
    "validation_data": {
        "supplier_name": "Corrected Supplier Name",
        "quantity": 101.00,
        "rate": 26.00
    },
    "is_approved": true,
    "comments": "Minor corrections made to quantity and rate"
}
```

#### Response Format
```json
{
    "success": true,
    "message": "Document validation completed",
    "data": {
        "scan_id": "123e4567-e89b-12d3-a456-426614174000",
        "status": "VALIDATED",
        "is_validated": true,
        "validated_by": "Admin User",
        "validated_at": "2025-08-06T16:35:00+05:30"
    }
}
```

---

## 🔄 Document Comparison Endpoints

### 9. Compare Documents
**POST** `/ocr/compare-documents/`

Compare two documents to identify matching and mismatching fields as per your PRD workflow.

#### Request Format
```json
{
    "document_type_1": "BILL",
    "scan_id_1": "123e4567-e89b-12d3-a456-426614174000",
    "document_type_2": "NINE_HOUR", 
    "scan_id_2": "456e7890-e89b-12d3-a456-426614174000"
}
```

#### Response Format
```json
{
    "success": true,
    "message": "Document comparison completed",
    "data": {
        "comparison_id": "comp12345-e89b-12d3-a456-426614174000",
        "comparison_type": "bill_vs_nine_hour",
        "matching_fields": [
            {
                "field": "supplier_name",
                "value": "ABC Grains Pvt Ltd"
            },
            {
                "field": "receiver_name", 
                "value": "Agra Rollers"
            },
            {
                "field": "rate",
                "value": 25.75
            },
            {
                "field": "weight",
                "value": 100.50
            }
        ],
        "mismatching_fields": [
            {
                "field": "total_amount",
                "value1": 2587.88,
                "value2": 2600.00
            }
        ],
        "match_percentage": 80.0,
        "can_proceed": false,
        "recommendation": "Review mismatching fields before proceeding"
    }
}
```

### Supported Comparison Types

#### Bill vs 9-Hour Comparison
**Fields Compared:**
- supplier_name
- receiver_name
- rate
- total_amount
- weight

#### Gate Pass vs 9-Hour Comparison
**Fields Compared:**
- supplier_name
- receiver_name
- rate
- total_amount
- weight

---

## 📊 Processing Status Values

| Status | Description | Progress % |
|--------|-------------|------------|
| `UPLOADED` | Document uploaded successfully | 10% |
| `PROCESSING` | OCR processing in progress | 50% |
| `COMPLETED` | OCR processing completed | 90% |
| `VALIDATED` | Document validated and approved | 100% |
| `FAILED` | Processing failed | 0% |

---

## 🔧 Error Responses

### Validation Errors
```json
{
    "success": false,
    "error": "Invalid upload data",
    "details": {
        "image": ["This field is required."],
        "document_type": ["This field is required."]
    }
}
```

### Processing Errors
```json
{
    "success": false,
    "error": "OCR processing failed",
    "details": "Unable to extract text from image. Please ensure image quality is sufficient."
}
```

### Authentication Errors
```json
{
    "success": false,
    "error": "Authentication credentials were not provided."
}
```

---

## 🎯 Business Workflow Integration

### According to your PRD, the OCR endpoints support:

#### 1. **State-Based Document Processing**
- **UP State**: Process Bill → 9-Hour → Gate Pass
- **xUP State**: Process Bill → Anuyog Patra

#### 2. **Document Comparison Workflow**
```
1. Scan Bill document
2. If state = "UP":
   - Scan 9-Hour document  
   - Scan Gate Pass document
   - Compare Bill vs 9-Hour
   - Compare Gate Pass vs 9-Hour
3. If state = "xUP":
   - Scan Anuyog Patra document
   - Compare Bill vs Anuyog Patra
4. Generate final weight bridge report
```

#### 3. **Validation Requirements**
- Documents with confidence < 85% require manual validation
- All mismatching fields must be resolved before proceeding
- Final approval required for document processing completion

#### 4. **Data Integration**
- Extracted supplier names automatically check against master supplier list
- Product names validate against product master data
- HSN codes cross-reference with product catalog
- Mandi license numbers verify against supplier records

---

## 🧪 Testing

Use the provided PowerShell test script:
```bash
powershell -ExecutionPolicy Bypass -File test_ocr_api.ps1
```

---

## 📈 Performance Specifications

- **Processing Time**: < 10 seconds per document (as per PRD requirement)
- **File Size Limit**: 10MB maximum
- **Supported Formats**: JPEG, PNG, TIFF, BMP
- **Confidence Threshold**: 85% for auto-approval
- **Concurrent Processing**: Multiple documents can be processed simultaneously

---

**🎉 Your OCR API is now ready for production document processing!**