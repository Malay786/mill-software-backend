# OCR API Testing Guide

## Base URL
```
http://localhost:8000/api/v1/ocr/
```

## Authentication
All endpoints require JWT authentication. First, get your access token:

```bash
curl -X POST http://localhost:8000/api/v1/users/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "your_username",
    "password": "your_password"
  }'
```

Save the `access` token from the response for use in subsequent requests.

---

## 1. Session Management

### Create OCR Session
```bash
curl -X POST http://localhost:8000/api/v1/ocr/create-session/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{}'
```

**Response:**
```json
{
  "success": true,
  "message": "OCR session created successfully. Please scan bill document first to extract vehicle number.",
  "data": {
    "session_id": "ocr_session_1234567890",
    "vehicle_number": null,
    "status": "UPLOADED",
    "next_step": "Scan bill document to extract vehicle number"
  }
}
```

### Get Active Sessions
```bash
curl -X GET http://localhost:8000/api/v1/ocr/sessions/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### Get Session Details
```bash
curl -X GET http://localhost:8000/api/v1/ocr/{session_id}/session-details/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### Discard Session
```bash
curl -X DELETE http://localhost:8000/api/v1/ocr/{session_id}/discard-session/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

---

## 2. Bill Document Processing (Page 1) - FIRST STEP

### Scan Bill Document
```bash
curl -X POST http://localhost:8000/api/v1/ocr/scan/bill/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -F "session_id=ocr_session_1234567890" \
  -F "image=@/path/to/bill_document.jpg"
```

**Response:**
```json
{
  "success": true,
  "message": "BILL document processed successfully",
  "data": {
    "session_id": "ocr_session_1234567890",
    "document_type": "BILL",
    "status": "COMPLETED",
    "confidence_score": 92.5,
    "extracted_data": {
      "bill_number": "BILL001",
      "date": "2024-01-15",
      "supplier_name": "ABC Suppliers",
      "vehicle_number": "UP32AB1234",
      "quantity": "5000 kg",
      "rate": "₹50/kg",
      "total_amount": "₹250000"
    },
    "processing_time": 2.34,
    "validation_required": false,
    "vehicle_number": "UP32AB1234",
    "is_up_vehicle": true,
    "required_documents": ["BILL", "NINE_HOUR", "GATE_PASS"],
    "next_steps": [
      "Scan 9-Hour document",
      "Scan Gate Pass document", 
      "Compare all documents",
      "Finalize weight bridge entry"
    ]
  }
}
```

### Validate Bill Data
```bash
curl -X POST http://localhost:8000/api/v1/ocr/validate/bill/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "ocr_session_1234567890",
    "validation_data": {
      "bill_number": "BILL001",
      "supplier_name": "ABC Suppliers Ltd",
      "quantity": "5000 kg"
    }
  }'
```

### Save Bill Data
```bash
curl -X POST http://localhost:8000/api/v1/ocr/save/bill/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "ocr_session_1234567890",
    "extracted_data": {
      "bill_number": "BILL001",
      "date": "2024-01-15",
      "supplier_name": "ABC Suppliers",
      "vehicle_number": "UP32AB1234",
      "quantity": "5000 kg",
      "rate": "₹50/kg",
      "total_amount": "₹250000"
    },
    "confidence_score": 92.5
  }'
```

---

## 3. 9-Hour Document Processing (Page 2) - UP Vehicles Only

### Scan 9-Hour Document
```bash
curl -X POST http://localhost:8000/api/v1/ocr/scan/nine-hour/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -F "session_id=ocr_session_1234567890" \
  -F "image=@/path/to/nine_hour_document.jpg"
```

### Validate 9-Hour Data
```bash
curl -X POST http://localhost:8000/api/v1/ocr/validate/nine-hour/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "ocr_session_1234567890",
    "validation_data": {
      "entry_time": "08:30",
      "exit_time": "17:30",
      "total_hours": "9"
    }
  }'
```

### Save 9-Hour Data
```bash
curl -X POST http://localhost:8000/api/v1/ocr/save/nine-hour/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "ocr_session_1234567890",
    "extracted_data": {
      "entry_time": "08:30",
      "exit_time": "17:30",
      "total_hours": "9",
      "vehicle_number": "UP32AB1234"
    },
    "confidence_score": 88.2
  }'
```

---

## 4. Gate Pass Document Processing (Page 3) - UP Vehicles Only

### Scan Gate Pass Document
```bash
curl -X POST http://localhost:8000/api/v1/ocr/scan/gate-pass/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -F "session_id=ocr_session_1234567890" \
  -F "image=@/path/to/gate_pass_document.jpg"
```

### Validate Gate Pass Data
```bash
curl -X POST http://localhost:8000/api/v1/ocr/validate/gate-pass/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "ocr_session_1234567890",
    "validation_data": {
      "gate_pass_number": "GP001",
      "entry_time": "08:30",
      "exit_time": "17:30"
    }
  }'
```

### Save Gate Pass Data
```bash
curl -X POST http://localhost:8000/api/v1/ocr/save/gate-pass/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "ocr_session_1234567890",
    "extracted_data": {
      "gate_pass_number": "GP001",
      "entry_time": "08:30",
      "exit_time": "17:30",
      "vehicle_number": "UP32AB1234"
    },
    "confidence_score": 85.7
  }'
```

---

## 5. Anuyog Patra Document Processing (Page 4) - Non-UP Vehicles Only

### Scan Anuyog Patra Document
```bash
curl -X POST http://localhost:8000/api/v1/ocr/scan/anuyog-patra/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -F "session_id=ocr_session_1234567890" \
  -F "image=@/path/to/anuyog_patra_document.jpg"
```

### Validate Anuyog Patra Data
```bash
curl -X POST http://localhost:8000/api/v1/ocr/validate/anuyog-patra/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "ocr_session_1234567890",
    "validation_data": {
      "anuyog_number": "AN001",
      "date": "2024-01-15",
      "quantity": "5000 kg"
    }
  }'
```

### Save Anuyog Patra Data
```bash
curl -X POST http://localhost:8000/api/v1/ocr/save/anuyog-patra/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "ocr_session_1234567890",
    "extracted_data": {
      "anuyog_number": "AN001",
      "date": "2024-01-15",
      "quantity": "5000 kg",
      "vehicle_number": "DL01AB1234"
    },
    "confidence_score": 90.1
  }'
```

---

## 6. Document Comparison & Weight Bridge (Page 5)

### Compare Documents
```bash
curl -X POST http://localhost:8000/api/v1/ocr/compare-documents/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "ocr_session_1234567890"
  }'
```

**Response:**
```json
{
  "success": true,
  "message": "Document comparison completed successfully",
  "data": {
    "session_id": "ocr_session_1234567890",
    "vehicle_number": "UP32AB1234",
    "is_up_vehicle": true,
    "required_documents": ["BILL", "NINE_HOUR", "GATE_PASS"],
    "uploaded_documents": ["BILL", "NINE_HOUR", "GATE_PASS"],
    "validation_status": "READY_FOR_WEIGHT_BRIDGE",
    "data_consistency": {
      "vehicle_number_match": true,
      "quantity_match": true,
      "date_match": true
    },
    "extracted_data": {
      "bill_data": { ... },
      "nine_hour_data": { ... },
      "gate_pass_data": { ... }
    }
  }
}
```

### Finalize Weight Bridge Entry
```bash
curl -X POST http://localhost:8000/api/v1/ocr/finalize-entry/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "ocr_session_1234567890",
    "gross_weight": 15000.50,
    "tare_weight": 5000.00,
    "supplier_id": "supplier_uuid_here"
  }'
```

**Response:**
```json
{
  "success": true,
  "message": "Weight bridge entry finalized successfully",
  "data": {
    "weight_bridge_entry_id": "wb_entry_uuid",
    "net_weight": 10000.50
  }
}
```

---

## Complete Workflow Examples

### Workflow 1: UP Vehicle (3 Documents)
```bash
# 1. Create session (no vehicle number needed)
curl -X POST http://localhost:8000/api/v1/ocr/create-session/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{}'

# 2. Scan Bill (extracts vehicle number and determines UP/non-UP)
curl -X POST http://localhost:8000/api/v1/ocr/scan/bill/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -F "session_id=ocr_session_1234567890" \
  -F "image=@bill.jpg"

# 3. Scan 9-Hour Document (only for UP vehicles)
curl -X POST http://localhost:8000/api/v1/ocr/scan/nine-hour/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -F "session_id=ocr_session_1234567890" \
  -F "image=@nine_hour.jpg"

# 4. Scan Gate Pass (only for UP vehicles)
curl -X POST http://localhost:8000/api/v1/ocr/scan/gate-pass/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -F "session_id=ocr_session_1234567890" \
  -F "image=@gate_pass.jpg"

# 5. Compare Documents
curl -X POST http://localhost:8000/api/v1/ocr/compare-documents/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"session_id": "ocr_session_1234567890"}'

# 6. Finalize Weight Bridge Entry
curl -X POST http://localhost:8000/api/v1/ocr/finalize-entry/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "ocr_session_1234567890",
    "gross_weight": 15000.50,
    "tare_weight": 5000.00,
    "supplier_id": "supplier_uuid_here"
  }'
```

### Workflow 2: Non-UP Vehicle (2 Documents)
```bash
# 1. Create session (no vehicle number needed)
curl -X POST http://localhost:8000/api/v1/ocr/create-session/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{}'

# 2. Scan Bill (extracts vehicle number and determines UP/non-UP)
curl -X POST http://localhost:8000/api/v1/ocr/scan/bill/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -F "session_id=ocr_session_1234567890" \
  -F "image=@bill.jpg"

# 3. Scan Anuyog Patra (only for non-UP vehicles)
curl -X POST http://localhost:8000/api/v1/ocr/scan/anuyog-patra/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -F "session_id=ocr_session_1234567890" \
  -F "image=@anuyog_patra.jpg"

# 4. Compare Documents
curl -X POST http://localhost:8000/api/v1/ocr/compare-documents/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"session_id": "ocr_session_1234567890"}'

# 5. Finalize Weight Bridge Entry
curl -X POST http://localhost:8000/api/v1/ocr/finalize-entry/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "ocr_session_1234567890",
    "gross_weight": 12000.00,
    "tare_weight": 4000.00,
    "supplier_id": "supplier_uuid_here"
  }'
```

---

## Testing with Postman

### 1. Set up Environment Variables
- `base_url`: `http://localhost:8000/api/v1`
- `access_token`: Your JWT access token

### 2. Create a Collection
Create a new collection called "OCR Processing" with the following requests:

#### Authentication Request
- **Method**: POST
- **URL**: `{{base_url}}/users/auth/login/`
- **Body** (raw JSON):
```json
{
  "username": "your_username",
  "password": "your_password"
}
```

#### Create Session
- **Method**: POST
- **URL**: `{{base_url}}/ocr/create-session/`
- **Headers**: `Authorization: Bearer {{access_token}}`
- **Body** (raw JSON):
```json
{}
```

#### Scan Bill Document
- **Method**: POST
- **URL**: `{{base_url}}/ocr/scan/bill/`
- **Headers**: `Authorization: Bearer {{access_token}}`
- **Body** (form-data):
  - `session_id`: `ocr_session_1234567890`
  - `image`: [Select file]

### 3. Test Sequence
1. Run the authentication request and save the `access` token
2. Create a session (no vehicle number needed)
3. Scan bill document first (extracts vehicle number and determines workflow)
4. Follow the next steps based on vehicle type (UP/non-UP)
5. Upload remaining documents
6. Compare documents
7. Finalize weight bridge entry

---

## Error Handling Examples

### Invalid Session ID
```json
{
  "success": false,
  "error": "Session data not found"
}
```

### Missing Bill Document
```json
{
  "success": false,
  "error": "Bill document must be scanned first to extract vehicle number"
}
```

### OCR Processing Failed
```json
{
  "success": false,
  "error": "OCR processing failed",
  "details": "Unable to extract text from image"
}
```

### Validation Failed
```json
{
  "success": false,
  "error": "Document validation failed",
  "details": "Required documents missing: NINE_HOUR, GATE_PASS"
}
```

---

## Testing Tips

1. **Start with Bill**: Always scan bill document first to extract vehicle number
2. **Vehicle Number Extraction**: Vehicle number is automatically extracted from bill document
3. **UP vs Non-UP Logic**: System automatically determines required documents based on vehicle number
4. **Image Quality**: Use clear, well-lit images for better OCR accuracy
5. **File Formats**: Support JPEG, PNG, PDF formats
6. **File Size**: Keep images under 10MB for optimal performance
7. **Session Management**: Always use the same session_id for related documents
8. **Error Handling**: Check response status and error messages
9. **Validation**: Use the validate endpoints to correct extracted data
10. **Redis Cache**: Data is stored in Redis until weight bridge entry is created
11. **Logging**: All activities are logged in the database for audit purposes

---

## Monitoring & Debugging

### Check Session Status
```bash
curl -X GET http://localhost:8000/api/v1/ocr/sessions/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### View Session Details
```bash
curl -X GET http://localhost:8000/api/v1/ocr/{session_id}/session-details/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### Check Processing Logs
Access Django admin at `http://localhost:8000/admin/` to view:
- OCR Sessions
- OCR Processing Logs
- Document Types
- Processing Statuses 