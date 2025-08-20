# Agra Rollers Backend API Guide

## Overview

The Agra Rollers Backend is a comprehensive Django REST API system designed for agricultural equipment and vehicle management. It provides APIs for user management, supplier management, product catalog, purchase orders, weight bridge operations, and OCR document processing.

## Base URL

```
http://localhost:8000/api/v1/
```

## Authentication

The API uses JWT (JSON Web Token) authentication. All endpoints require authentication unless specified otherwise.

### Authentication Endpoints

#### Login
```http
POST /api/v1/users/auth/login/
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "password123"
}
```

**Response:**
```json
{
  "access": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
}
```

#### Refresh Token
```http
POST /api/v1/users/auth/refresh/
Content-Type: application/json

{
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
}
```

**Response:**
```json
{
  "access": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
}
```

## API Endpoints

### 1. User Management (`/api/v1/users/`)

#### List Users
```http
GET /api/v1/users/
Authorization: Bearer <access_token>
```

**Permission:** Admin only

**Query Parameters:**
- `role`: Filter by user role (ADMIN, WEIGHT_OPERATOR, DATA_ENTRY, ACCOUNTANT, SUPERVISOR, SUPPLIER)
- `is_active`: Filter by active status (true/false)
- `search`: Search in name, email, phone
- `ordering`: Sort by name, email, created_at, role
- `page`: Page number for pagination

**Response:**
```json
{
  "count": 10,
  "next": "http://localhost:8000/api/v1/users/?page=2",
  "previous": null,
  "results": [
    {
      "user_id": "uuid",
      "name": "John Doe",
      "email": "john@example.com",
      "phone": "+919876543210",
      "role": "ADMIN",
      "is_active": true,
      "created_at": "2024-01-15T10:30:00Z"
    }
  ]
}
```

#### Get Current User Profile
```http
GET /api/v1/users/profile/
Authorization: Bearer <access_token>
```

**Permission:** Any authenticated user

**Response:**
```json
{
  "success": true,
  "data": {
    "user_id": "uuid",
    "name": "John Doe",
    "email": "john@example.com",
    "phone": "+919876543210",
    "is_active": true,
    "created_at": "2024-01-15T10:30:00Z",
    "updated_at": "2024-01-15T10:30:00Z"
  }
}
```

**Note:** Role field is excluded for security reasons.

#### Create User
```http
POST /api/v1/users/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "name": "Jane Smith",
  "email": "jane@example.com",
  "phone": "+919876543211",
  "password": "password123",
  "role": "DATA_ENTRY"
}
```

**Permission:** Admin only

**Response:**
```json
{
    "success": true,
    "message": "User created successfully",
    "data": {
        "user_id": "123e4567-e89b-12d3-a456-426614174000",
        "name": "Jane Smith",
        "email": "jane@example.com",
        "phone": "+919876543211",
        "role": "DATA_ENTRY",
        "is_active": true,
        "created_at": "2025-08-05T16:30:00+05:30",
        "updated_at": "2025-08-05T16:30:00+05:30"
    }
}
```

**Status:** 201 Created

#### Get User Details
```http
GET /api/v1/users/{user_id}/
Authorization: Bearer <access_token>
```

**Permission:** Admin only

#### Update User
```http
PUT /api/v1/users/{user_id}/
PATCH /api/v1/users/{user_id}/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "name": "Jane Smith Updated",
  "email": "jane.updated@example.com",
  "phone": "+919876543212",
  "role": "ACCOUNTANT"
}
```

**Permission:** Admin only

#### Change Password
```http
POST /api/v1/users/{user_id}/change-password/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "new_password": "newpassword123"
}
```

#### Activate/Deactivate User
```http
POST /api/v1/users/{user_id}/activate/
POST /api/v1/users/{user_id}/deactivate/
Authorization: Bearer <access_token>
```

### 2. Supplier Management (`/api/v1/suppliers/`)

#### List Suppliers
```http
GET /api/v1/suppliers/
Authorization: Bearer <access_token>
```

**Query Parameters:**
- `search`: Search in name, license_no, gst_no
- `ordering`: Sort by name, created_at
- `page`: Page number for pagination

**Response:**
```json
{
  "count": 5,
  "next": null,
  "previous": null,
  "results": [
    {
      "supplier_id": "uuid",
      "name": "ABC Suppliers Pvt Ltd",
      "license_no": "LIC123456",
      "gst_no": "GST123456789",
      "mandi_samiti_name": "Agra Mandi Samiti",
      "address": "123 Main Street, Agra",
      "phone": "+919876543210",
      "created_at": "2024-01-15T10:30:00Z"
    }
  ]
}
```

#### Create Supplier
```http
POST /api/v1/suppliers/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "name": "XYZ Suppliers",
  "license_no": "LIC789012",
  "gst_no": "GST987654321",
  "mandi_samiti_name": "Delhi Mandi Samiti",
  "address": "456 Business Avenue, Delhi",
  "phone": "+919876543211"
}
```

#### Get Supplier Details
```http
GET /api/v1/suppliers/{supplier_id}/
Authorization: Bearer <access_token>
```

#### Update Supplier
```http
PUT /api/v1/suppliers/{supplier_id}/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "name": "XYZ Suppliers Updated",
  "license_no": "LIC789013",
  "gst_no": "GST987654322",
  "mandi_samiti_name": "Delhi Mandi Samiti",
  "address": "456 Business Avenue, New Delhi",
  "phone": "+919876543212"
}
```

#### Get Suppliers Dropdown
```http
GET /api/v1/suppliers/dropdown/
Authorization: Bearer <access_token>
```

**Response:**
```json
[
  {
    "supplier_id": "uuid",
    "name": "ABC Suppliers Pvt Ltd"
  }
]
```

#### Get Supplier Name by GST Number
```http
GET /api/v1/suppliers/gst-name/?gst_no=GST123456789
Authorization: Bearer <access_token>
```

**Query Parameters:**
- `gst_no` (required): GST number to search for

**Success Response:**
```json
{
  "success": true,
  "data": {
    "supplier_id": "uuid",
    "name": "ABC Suppliers Pvt Ltd",
    "gst_no": "GST123456789"
  }
}
```

**Error Response (404 Not Found):**
```json
{
  "success": false,
  "message": "Supplier with GST number \"GST123456789\" not found"
}
```

**Error Response (400 Bad Request):**
```json
{
  "success": false,
  "message": "GST number parameter \"gst_no\" is required"
}
```

### 3. Product Management (`/api/v1/products/`)

#### List Products
```http
GET /api/v1/products/
Authorization: Bearer <access_token>
```

**Query Parameters:**
- `search`: Search in name, hsn_code
- `ordering`: Sort by name, created_at
- `page`: Page number for pagination

**Response:**
```json
{
  "count": 3,
  "next": null,
  "previous": null,
  "results": [
    {
      "product_id": "uuid",
      "name": "Wheat",
      "hsn_code": "1001",
      "created_at": "2024-01-15T10:30:00Z"
    }
  ]
}
```

#### Create Product
```http
POST /api/v1/products/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "name": "Rice",
  "hsn_code": "1006"
}
```

#### Get Product Details
```http
GET /api/v1/products/{product_id}/
Authorization: Bearer <access_token>
```

#### Update Product
```http
PUT /api/v1/products/{product_id}/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "name": "Basmati Rice",
  "hsn_code": "1006"
}
```

#### Get Products Dropdown
```http
GET /api/v1/products/dropdown/
Authorization: Bearer <access_token>
```

#### Get HSN Codes
```http
GET /api/v1/products/hsn-codes/
Authorization: Bearer <access_token>
```

### 4. Purchase Orders (`/api/v1/purchase-orders/`)

#### List Purchase Orders
```http
GET /api/v1/purchase-orders/
Authorization: Bearer <access_token>
```

**Query Parameters:**
- `supplier`: Filter by supplier ID
- `status`: Filter by status (OPEN, PARTIAL, CLOSED)
- `po_date`: Filter by PO date
- `delivery_date`: Filter by delivery date
- `search`: Search in po_no, supplier name
- `ordering`: Sort by po_date, created_at
- `page`: Page number for pagination

**Response:**
```json
{
  "count": 2,
  "next": null,
  "previous": null,
  "results": [
    {
      "po_id": "uuid",
      "po_no": "PO-2024-001",
      "supplier": {
        "supplier_id": "uuid",
        "name": "ABC Suppliers Pvt Ltd"
      },
      "created_by": {
        "user_id": "uuid",
        "name": "John Doe"
      },
      "po_date": "2024-01-15",
      "delivery_date": "2024-01-20",
      "status": "OPEN",
      "total_quantity": 1000.00,
      "total_amount": 50000.00,
      "order_items": [
        {
          "order_item_id": "uuid",
          "product": {
            "product_id": "uuid",
            "name": "Wheat"
          },
          "quantity": 1000.00,
          "rate": 50.00,
          "total_value": 50000.00
        }
      ],
      "created_at": "2024-01-15T10:30:00Z"
    }
  ]
}
```

#### Create Purchase Order
```http
w
```

**Note:** PO number (`po_no`) is auto-generated by the backend in format `PO-YYYY-XXXX` (e.g., PO-2024-0001). Do not include it in the request payload.

#### Get Purchase Order Details
```http
GET /api/v1/purchase-orders/{po_id}/
Authorization: Bearer <access_token>
```

#### Update Purchase Order
```http
PUT /api/v1/purchase-orders/{po_id}/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "po_no": "PO-2024-002-UPDATED",
  "supplier": "supplier-uuid",
  "po_date": "2024-01-16",
  "delivery_date": "2024-01-22",
  "order_items": [
    {
      "product": "product-uuid",
      "quantity": 600.00,
      "rate": 45.00
    }
  ]
}
```

#### Get PO Status
```http
GET /api/v1/purchase-orders/{po_id}/status/
Authorization: Bearer <access_token>
```

#### Update PO Status
```http
PATCH /api/v1/purchase-orders/{po_id}/status/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "status": "PARTIAL"
}
```

### 5. Order Items (`/api/v1/order-items/`)

#### List Order Items
```http
GET /api/v1/order-items/
Authorization: Bearer <access_token>
```

**Query Parameters:**
- `po`: Filter by purchase order ID
- `product`: Filter by product ID
- `search`: Search in product name
- `ordering`: Sort by created_at
- `page`: Page number for pagination

#### Create Order Item
```http
POST /api/v1/order-items/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "po": "po-uuid",
  "product": "product-uuid",
  "quantity": 200.00,
  "rate": 55.00
}
```

#### Bulk Update Order Items
```http
POST /api/v1/order-items/bulk-update/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "items": [
    {
      "order_item_id": "item-uuid",
      "quantity": 250.00,
      "rate": 60.00
    }
  ]
}
```

#### Get Analytics
```http
GET /api/v1/order-items/analytics/
Authorization: Bearer <access_token>
```

### 6. Weight Bridge (`/api/v1/weight-bridge/`)

#### Weight Bridge Entries

##### List Entries
```http
GET /api/v1/weight-bridge/api/entries/
Authorization: Bearer <access_token>
```

**Query Parameters:**
- `vehicle_no`: Filter by vehicle number
- `supplier`: Filter by supplier ID
- `entry_time`: Filter by entry time
- `search`: Search in vehicle_no, supplier name
- `ordering`: Sort by entry_time, net_weight, total_amt
- `page`: Page number for pagination

**Response:**
```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "weight_entry_id": "uuid",
      "vehicle_no": "MH12AB1234",
      "gross_weight": 15000.50,
      "tare_weight": 5000.00,
      "net_weight": 10000.50,
      "supplier": {
        "supplier_id": "uuid",
        "name": "ABC Suppliers Pvt Ltd"
      },
      "entry_time": "2024-01-15T10:30:00Z",
      "total_amt": 100000.00,
      "bag_quantity": 100,
      "rate": 1000.00,
      "created_at": "2024-01-15T10:30:00Z"
    }
  ]
}
```

##### Create Entry
```http
POST /api/v1/weight-bridge/api/entries/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "vehicle_no": "MH12CD5678",
  "gross_weight": 12000.00,
  "tare_weight": 4000.00,
  "supplier": "supplier-uuid",
  "entry_time": "2024-01-15T11:00:00Z",
  "total_amt": 80000.00,
  "bag_quantity": 80,
  "rate": 1000.00
}
```

##### Get Entry Details
```http
GET /api/v1/weight-bridge/api/entries/{entry_id}/
Authorization: Bearer <access_token>
```

##### Get Entries Without Deductions
```http
GET /api/v1/weight-bridge/api/entries/without_deductions/
Authorization: Bearer <access_token>
```

##### Get Today's Vehicle Numbers
```http
GET /api/v1/weight-bridge/api/entries/today_vehicles/
Authorization: Bearer <access_token>
```

**Response:**
```json
{
  "date": "2024-01-15",
  "vehicle_count": 3,
  "vehicles": [
    "MH12AB1234",
    "MH12CD5678",
    "MH12EF9012"
  ]
}
```

##### Get Vehicle Details
```http
GET /api/v1/weight-bridge/api/entries/vehicle_details/?vehicle_no=MH12AB1234
Authorization: Bearer <access_token>
```

##### Get Truckout Entries
```http
GET /api/v1/weight-bridge/api/entries/truckout_entries/
Authorization: Bearer <access_token>
```

**Query Parameters:**
- `vehicle_no`: Filter by vehicle number (partial match)
- `supplier`: Filter by supplier ID
- `date_from`: Filter from date (YYYY-MM-DD format)
- `date_to`: Filter to date (YYYY-MM-DD format)
- `page`: Page number for pagination

**Response:**
```json
{
  "count": 3,
  "next": null,
  "previous": null,
  "results": [
    {
      "weight_entry_id": "550e8400-e29b-41d4-a716-446655440001",
      "vehicle_no": "MH12AB1234",
      "gross_weight": 15000.50,
      "tare_weight": 5000.00,
      "net_weight": 10000.50,
      "bill_weight": 10000.50,
      "supplier": {
        "supplier_id": "550e8400-e29b-41d4-a716-446655440002",
        "name": "ABC Suppliers Pvt Ltd",
        "license_no": "LIC123456",
        "gst_no": "GST123456789"
      },
      "entry_time": "2024-01-15T10:30:00Z",
      "truckout_time": "2024-01-15T14:30:00Z",
      "bag_quantity": 100,
      "rate": 1000.00,
      "total_amount": 100000.00,
      "po_no": "PO-2024-0001",
      "bill_no": "BILL001",
      
      "created_at": "2024-01-15T10:30:00Z",
      "deduction": {
        "deduction_id": "550e8400-e29b-41d4-a716-446655440003",
        "total_deduction_amount": 5000.00,
        "final_amount": 95000.00,
        "op_inop": "op"
      }
    },
    {
      "weight_entry_id": "550e8400-e29b-41d4-a716-446655440004",
      "vehicle_no": "UP32CD5678",
      "gross_weight": 18000.75,
      "tare_weight": 6000.00,
      "net_weight": 12000.75,
      "bill_weight": 12000.75,
      "supplier": {
        "supplier_id": "550e8400-e29b-41d4-a716-446655440005",
        "name": "XYZ Trading Company",
        "license_no": "LIC789012",
        "gst_no": "GST987654321"
      },
      "entry_time": "2024-01-15T11:45:00Z",
      "truckout_time": "2024-01-15T16:20:00Z",
      "bag_quantity": 120,
      "rate": 1200.00,
      "total_amount": 144000.00,
      "po_no": "PO-2024-0002",
      "bill_no": "BILL002",
      
      "created_at": "2024-01-15T11:45:00Z",
      "deduction": null
    },
    {
      "weight_entry_id": "550e8400-e29b-41d4-a716-446655440006",
      "vehicle_no": "DL01EF9012",
      "gross_weight": 12000.25,
      "tare_weight": 4000.00,
      "net_weight": 8000.25,
      "bill_weight": 8000.25,
      "supplier": {
        "supplier_id": "550e8400-e29b-41d4-a716-446655440007",
        "name": "PQR Agro Products",
        "license_no": "LIC345678",
        "gst_no": "GST456789123"
      },
      "entry_time": "2024-01-15T13:15:00Z",
      "truckout_time": "2024-01-15T17:45:00Z",
      "bag_quantity": 80,
      "rate": 900.00,
      "total_amount": 72000.00,
      "po_no": null,
      "bill_no": null,
      "bill_amount": 0.00,
      "created_at": "2024-01-15T13:15:00Z",
      "deduction": {
        "deduction_id": "550e8400-e29b-41d4-a716-446655440008",
        "total_deduction_amount": 3000.00,
        "final_amount": 69000.00,
        "op_inop": "inop"
      }
    }
  ]
}
```

**Response Field Descriptions:**

- **`count`**: Total number of truckout entries
- **`next`/`previous`**: Pagination links (null if no pagination)
- **`results`**: Array of truckout entries, each containing:

### **Entry Details:**
- **`weight_entry_id`**: Unique identifier for the weight entry
- **`vehicle_no`**: Vehicle registration number
- **`gross_weight`**: Total weight with load
- **`tare_weight`**: Empty vehicle weight
- **`net_weight`**: Cargo weight (gross - tare)
- **`bill_weight`**: Weight used for billing
- **`entry_time`**: When the truck entered
- **`truckout_time`**: When the truck left (updated_at timestamp)
- **`bag_quantity`**: Number of bags
- **`rate`**: Rate per unit
- **`total_amount`**: Total amount
- **`po_no`**: Purchase order number (can be null)
- **`bill_no`**: Bill/invoice number (can be null)
Removed: bill_amount

### **Supplier Information:**
- **`supplier_id`**: Unique supplier identifier
- **`name`**: Supplier company name
- **`license_no`**: Supplier license number
- **`gst_no`**: Supplier GST number

### **Deduction Information (if available):**
- **`deduction_id`**: Unique deduction identifier
- **`total_deduction_amount`**: Total deductions applied
- **`final_amount`**: Final amount after deductions
- **`op_inop`**: OP/INOP status
- **`deduction`**: Can be `null` if no deduction record exists

**Note:** This endpoint returns only entries where `truckout=True` (trucks that have completed delivery and left the premises).

##### Get QA Panel Entries
```http
GET /api/v1/weight-bridge/entries/qa_panel/
Authorization: Bearer <access_token>
```

**Description:** Get weight bridge entries that are ready for QA review (truckout=True and qa_status=False).

**Query Parameters:**
- `vehicle_no`: Filter by vehicle number (partial match)
- `supplier`: Filter by supplier ID
- `date_from`: Filter from date (YYYY-MM-DD format)
- `date_to`: Filter to date (YYYY-MM-DD format)
- `page`: Page number for pagination

**Response:**
```json
{
  "count": 2,
  "next": null,
  "previous": null,
  "results": [
    {
      "weight_entry_id": "550e8400-e29b-41d4-a716-446655440001",
      "vehicle_no": "MH12AB1234",
      "gross_weight": 15000.50,
      "tare_weight": 5000.00,
      "net_weight": 10000.50,
      "bill_weight": 10000.50,
      "supplier": {
        "supplier_id": "550e8400-e29b-41d4-a716-446655440002",
        "name": "ABC Suppliers Pvt Ltd",
        "license_no": "LIC123456",
        "gst_no": "GST123456789"
      },
      "entry_time": "2024-01-15T10:30:00Z",
      "truckout_time": "2024-01-15T14:30:00Z",
      "bag_quantity": 100,
      "rate": 1000.00,
      "total_amount": 100000.00,
      "po_no": "PO-2024-0001",
      "bill_no": "BILL001",
      "truckout": true,
      "qa_status": false,
      "created_at": "2024-01-15T10:30:00Z"
    }
  ]
}
```

##### Update QA Status
```http
PATCH /api/v1/weight-bridge/entries/{entry_id}/update_qa_status/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "qa_status": true
}
```

**Description:** Update the QA status for a weight bridge entry. Only works for entries where truckout=True.

**Request Body:**
- `qa_status` (boolean, required): New QA status (true for passed, false for failed)

**Response:**
```json
{
  "weight_entry_id": "550e8400-e29b-41d4-a716-446655440001",
  "vehicle_no": "MH12AB1234",
  "gross_weight": 15000.50,
  "tare_weight": 5000.00,
  "net_weight": 10000.50,
  "bill_weight": 10000.50,
  "supplier": {
    "supplier_id": "550e8400-e29b-41d4-a716-446655440002",
    "name": "ABC Suppliers Pvt Ltd",
    "license_no": "LIC123456",
    "gst_no": "GST123456789"
  },
  "entry_time": "2024-01-15T10:30:00Z",
  "truckout_time": "2024-01-15T14:30:00Z",
  "bag_quantity": 100,
  "rate": 1000.00,
  "total_amount": 100000.00,
  "po_no": "PO-2024-0001",
  "bill_no": "BILL001",
  "truckout": true,
  "qa_status": true,
  "created_at": "2024-01-15T10:30:00Z"
}
```

**Error Responses:**
- `400 Bad Request`: If qa_status is not provided or not a boolean
- `400 Bad Request`: If trying to update QA status for an entry that is not trucked out
- `500 Internal Server Error`: If there's an error updating the entry

**Query Parameters:**
- `vehicle_no`: Vehicle number (required)

**Response:**
```json
{
  "vehicle_no": "MH12AB1234",
  "total_entries": 2,
  "entries": [
    {
      "weight_entry_id": "uuid",
      "vehicle_no": "MH12AB1234",
      "tare_weight": 5000.00,
      "gross_weight": 15000.50,
      "net_weight": 10000.50,
      "supplier": {
        "name": "ABC Suppliers Pvt Ltd",
        "license_no": "LIC123456",
        "mandi_samiti_name": "Agra Mandi Samiti"
      },
      "bag_quantity": 100,
      "rate": 1000.00,
      "total_amount": 100000.00,
      "entry_time": "2024-01-15T10:30:00Z",
      "created_at": "2024-01-15T10:30:00Z",
      "deduction": {
        "deduction_id": "uuid",
        "total_deduction_amount": 5000.00,
        "final_amount": 95000.00,
        "broker": "k",
        "op_inop": "op",
        "up_oup": "up",
        "moisture_content": 12.5,
        "protein_content": 8.2
      }
    }
  ]
}
```

##### Get Today's Summary
```http
GET /api/v1/weight-bridge/api/entries/today_summary/
Authorization: Bearer <access_token>
```

**Response:**
```json
{
  "date": "2024-01-15",
  "total_entries": 3,
  "entries": [
    {
      "vehicle_no": "MH12AB1234",
      "tare_weight": 5000.00,
      "bill_weight": 10000.50,
      "supplier": "ABC Suppliers Pvt Ltd",
      "bag_quantity": 100,
      "mandi_samiti_name": "Agra Mandi Samiti",
      "supplier_license_no": "LIC123456",
      "rate": 1000.00,
      "total_amount": 100000.00,
      "entry_time": "2024-01-15 10:30:00",
      "weight_entry_id": "uuid"
    },
    {
      "vehicle_no": "MH12CD5678",
      "tare_weight": 4000.00,
      "bill_weight": 8000.00,
      "supplier": "XYZ Traders",
      "bag_quantity": 80,
      "mandi_samiti_name": "Delhi Mandi Samiti",
      "supplier_license_no": "LIC789012",
      "rate": 1000.00,
      "total_amount": 80000.00,
      "entry_time": "2024-01-15 11:00:00",
      "weight_entry_id": "uuid"
    }
  ]
}
```

##### Mark Truck as Out
```http
POST /api/v1/weight-bridge/api/entries/truck_out/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "vehicle_no": "MH12AB1234"
}
```

**Response:**
```json
{
  "message": "Truck MH12AB1234 marked as out successfully",
  "weight_entry": {
    "weight_entry_id": "uuid",
    "vehicle_no": "MH12AB1234",
    "gross_weight": 15000.50,
    "tare_weight": 5000.00,
    "net_weight": 10000.50,
    "supplier": {
      "supplier_id": "uuid",
      "name": "ABC Suppliers Pvt Ltd"
    },
    "entry_time": "2024-01-15T10:30:00Z",
    "total_amt": 100000.00,
    "bag_quantity": 100,
    "rate": 1000.00,
    "truckout": true,
    "created_at": "2024-01-15T10:30:00Z",
    "updated_at": "2024-01-15T11:45:00Z"
  }
}
```

**Error Responses:**
```json
{
  "error": "vehicle_no is required in request body"
}
```

```json
{
  "error": "No active entry found for vehicle MH12AB1234 or truck is already marked as out"
}
```

#### Deduction Configurations

##### List Configurations
```http
GET /api/v1/weight-bridge/api/deduction-configs/
Authorization: Bearer <access_token>
```

**Query Parameters:**
- `bardana_type`: Filter by bardana type (jute/plastic)
- `broker`: Filter by broker type (k/s/p/u/r/a/v)
- `op_inop`: Filter by OP/INOP status
- `up_oup`: Filter by UP/OUP status
- `is_active`: Filter by active status
- `ordering`: Sort by bardana_type, broker, dalali_factor
- `page`: Page number for pagination

**Response:**
```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "config_id": "uuid",
      "bardana_type": "jute",
      "bardana_type_display": "Jute",
      "dalali_factor": 6.00,
      "broker": "k",
      "broker_display": "K",
      "op_inop": "op",
      "op_inop_display": "OP",
      "up_oup": "up",
      "up_oup_display": "UP",
      "is_active": true,
      "created_at": "2024-01-15T10:30:00Z"
    }
  ]
}
```

##### Create Configuration
```http
POST /api/v1/weight-bridge/api/deduction-configs/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "bardana_type": "plastic",
  "dalali_factor": 6.00,
  "broker": "v",
  "op_inop": "inop",
  "up_oup": "oup"
}
```

##### Get Configurations by Broker
```http
GET /api/v1/weight-bridge/api/deduction-configs/by_broker/
Authorization: Bearer <access_token>
```

#### Weight Bridge Deductions

##### List Deductions
```http
GET /api/v1/weight-bridge/api/deductions/
Authorization: Bearer <access_token>
```

**Query Parameters:**
- `weight_entry__vehicle_no`: Filter by vehicle number
- `weight_entry__supplier`: Filter by supplier ID
- `broker`: Filter by broker type
- `op_inop`: Filter by OP/INOP status
- `up_oup`: Filter by UP/OUP status
- `created_at`: Filter by creation date
- `search`: Search in vehicle_no, supplier name
- `ordering`: Sort by created_at, total_deduction_amount, final_amount
- `page`: Page number for pagination

**Response:**
```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "deduction_id": "uuid",
      "weight_entry": {
        "weight_entry_id": "uuid",
        "vehicle_no": "MH12AB1234",
        "net_weight": 10000.50,
        "total_amt": 100000.00
      },
      "protein_content": 12.5,
      "moisture_content": 13.2,
      "moisture_deduction_percentage": 0.00,
      "moisture_deduction_amount": 0.00,
      "hecto_litre_weight": 78.5,
      "jute_bags_count": 50,
      "plastic_bags_count": 10,
      "total_bags": 60,
      "bardana_deduction_amount": 0.00,
      "broker": "k",
      "broker_display": "K",
      "op_inop": "op",
      "op_inop_display": "OP",
      "up_oup": "up",
      "up_oup_display": "UP",
      "dalali_amount": 60003.00,
      "labour_amount": 60003.00,
      "tds_amount": 100.00,
      "cd1_percentage_amount": 0.00,
      "total_deduction_amount": 120006.00,
      "final_amount": -20106.00,
      "moisture_remark": "High moisture content observed",
      "bardana_remark": "Mixed bag types as per supplier",
      "created_at": "2024-01-15T10:30:00Z"
    }
  ]
}
```

##### Create Deduction
```http
POST /api/v1/weight-bridge/api/deductions/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "weight_entry_id": "entry-uuid",
  "protein_content": 12.5,
  "moisture_content": 13.2,
  "hecto_litre_weight": 78.5,
  "jute_bags_count": 50,
  "plastic_bags_count": 10,
  "broker": "k",
  "op_inop": "op",
  "up_oup": "up",
  "moisture_remark": "High moisture content observed",
  "bardana_remark": "Mixed bag types as per supplier"
}
```

##### Get Deduction Summary
```http
GET /api/v1/weight-bridge/api/deductions/summary/
Authorization: Bearer <access_token>
```

**Query Parameters:**
- `start_date`: Start date for summary (YYYY-MM-DD)
- `end_date`: End date for summary (YYYY-MM-DD)

**Response:**
```json
{
  "total_entries": 150,
  "total_deduction_amount": 750000.00,
  "total_moisture_deduction": 5000.00,
  "total_bardana_deduction": 3000.00,
  "total_dalali_amount": 450000.00,
  "total_labour_amount": 450000.00,
  "total_tds_amount": 1500.00,
  "total_cd1_amount": 750.00,
  "total_bags": 1500,
  "total_jute_bags": 1000,
  "total_plastic_bags": 500,
  "total_final_amount": 247250.00,
  "avg_moisture": 12.8
}
```

##### Get Deductions by Supplier
```http
GET /api/v1/weight-bridge/api/deductions/by_supplier/
Authorization: Bearer <access_token>
```

##### Get Deductions by Broker
```http
GET /api/v1/weight-bridge/api/deductions/by_broker/
Authorization: Bearer <access_token>
```

##### Recalculate Deduction
```http
POST /api/v1/weight-bridge/api/deductions/{deduction_id}/recalculate/
Authorization: Bearer <access_token>
```

### 7. OCR Processing (`/api/v1/ocr/`)

The OCR system provides comprehensive document processing capabilities for agricultural supply chain management. It supports multiple document types and follows a session-based workflow.

#### Session Management

##### Create OCR Session
```http
POST /api/v1/ocr/create-session/
Authorization: Bearer <access_token>
```

**Response:**
```json
{
  "success": true,
  "message": "OCR session created successfully. Please scan bill document first to extract vehicle number.",
  "data": {
    "session_id": "uuid",
    "vehicle_number": null,
    "status": "UPLOADED",
    "next_step": "Scan bill document to extract vehicle number"
  }
}
```

##### Get Session Details
```http
GET /api/v1/ocr/{session_id}/session-details/
Authorization: Bearer <access_token>
```

**Response:**
```json
{
  "success": true,
  "data": {
    "session_id": "uuid",
    "vehicle_number": "UP32AB1234",
    "status": "READY_FOR_WEIGHT_BRIDGE",
    "documents_data": {
      "BILL": {
        "extracted_data": {...},
        "validation_data": {...},
        "confidence_score": 95.5
      },
      "NINE_HOUR": {...},
      "GATE_PASS": {...}
    },
    "weight_bridge_ready": true,
    "weight_bridge_data": {
      "vehicle_no": "UP32AB1234",
      "supplier_name": "ABC Trading Company",
      "supplier_id": "uuid",
      "product_name": "Wheat",
      "rate": 2500.0,
      "bag_quantity": "40",
      "total_amt": 250000.0,
      "is_up_vehicle": true
    }
  }
}
```

##### Get All Sessions
```http
GET /api/v1/ocr/sessions/
Authorization: Bearer <access_token>
```

**Response:**
```json
{
  "success": true,
  "data": [
    {
      "session_id": "uuid",
      "vehicle_number": "UP32AB1234",
      "status": "READY_FOR_WEIGHT_BRIDGE",
      "created_at": "2024-01-15T10:30:00Z"
    }
  ]
}
```

##### Discard Session
```http
DELETE /api/v1/ocr/{session_id}/discard-session/
Authorization: Bearer <access_token>
```

**Response:**
```json
{
  "success": true,
  "message": "Session discarded successfully"
}
```

#### Document Scanning (OCR Processing)

##### Scan Bill Document
```http
POST /api/v1/ocr/scan/bill/
Authorization: Bearer <access_token>
Content-Type: multipart/form-data

Form Data:
- session_id: "uuid"
- image: <file>
```

**Response:**
```json
{
  "success": true,
  "data": {
    "extracted_data": {
      "supplier_name": "ABC Trading Company",
      "receiver_name": "XYZ Industries",
      "vehicle_number": "UP32AB1234",
      "product_name": "Wheat",
      "quantity": 1000.0,
      "rate": 2500.0,
      "value_of_supply": 250000.0,
      "bag_count": "40"
    },
    "confidence_score": 95.5
  }
}
```

##### Scan 9-Hour Document
```http
POST /api/v1/ocr/scan/nine-hour/
Authorization: Bearer <access_token>
Content-Type: multipart/form-data

Form Data:
- session_id: "uuid"
- image: <file>
```

##### Scan Gate Pass Document
```http
POST /api/v1/ocr/scan/gate-pass/
Authorization: Bearer <access_token>
Content-Type: multipart/form-data

Form Data:
- session_id: "uuid"
- image: <file>
```

##### Scan Anuyog Patra Document
```http
POST /api/v1/ocr/scan/anuyog-patra/
Authorization: Bearer <access_token>
Content-Type: multipart/form-data

Form Data:
- session_id: "uuid"
- image: <file>
```

#### Document Validation

##### Validate Bill Data
```http
POST /api/v1/ocr/validate/bill/
Authorization: Bearer <access_token>
Content-Type: application/x-www-form-urlencoded

Form Data:
- session_id: "uuid"
- validation_data[supplier_name]: "ABC Trading Company"
- validation_data[receiver_name]: "XYZ Industries"
- validation_data[vehicle_number]: "UP32AB1234"
- validation_data[product_name]: "Wheat"
- validation_data[quantity]: "1000"
- validation_data[rate]: "2500"
- validation_data[value_of_supply]: "250000"
- validation_data[bag_count]: "40"
```

**Response:**
```json
{
  "success": true,
  "message": "Bill data validated successfully",
  "data": {
    "validation_status": "VALIDATED",
    "validated_fields": ["supplier_name", "vehicle_number", "product_name"]
  }
}
```

##### Validate 9-Hour Data
```http
POST /api/v1/ocr/validate/nine-hour/
Authorization: Bearer <access_token>
Content-Type: application/x-www-form-urlencoded

Form Data:
- session_id: "uuid"
- validation_data[supplier_name]: "ABC Trading Company"
- validation_data[receiver_name]: "XYZ Industries"
- validation_data[rate]: "2500"
- validation_data[total_amount]: "250000"
- validation_data[weight]: "1000"
```

##### Validate Gate Pass Data
```http
POST /api/v1/ocr/validate/gate-pass/
Authorization: Bearer <access_token>
Content-Type: application/x-www-form-urlencoded

Form Data:
- session_id: "uuid"
- validation_data[supplier_name]: "ABC Trading Company"
- validation_data[receiver_name]: "XYZ Industries"
- validation_data[rate]: "2500"
- validation_data[total_amount]: "250000"
- validation_data[weight]: "1000"
- validation_data[product_name]: "Wheat"
```

##### Validate Anuyog Patra Data
```http
POST /api/v1/ocr/validate/anuyog-patra/
Authorization: Bearer <access_token>
Content-Type: application/x-www-form-urlencoded

Form Data:
- session_id: "uuid"
- validation_data[supplier_name]: "ABC Trading Company"
- validation_data[receiver_name]: "XYZ Industries"
- validation_data[rate]: "2500"
- validation_data[total_amount]: "250000"
- validation_data[weight]: "1000"
- validation_data[product_name]: "Wheat"
```

#### Document Saving

##### Save Bill Data
```http
POST /api/v1/ocr/save/bill/
Authorization: Bearer <access_token>
Content-Type: application/x-www-form-urlencoded

Form Data:
- session_id: "uuid"
- extracted_data[supplier_name]: "ABC Trading Company"
- extracted_data[receiver_name]: "XYZ Industries"
- extracted_data[vehicle_number]: "UP32AB1234"
- extracted_data[product_name]: "Wheat"
- extracted_data[quantity]: "1000"
- extracted_data[rate]: "2500"
- extracted_data[value_of_supply]: "250000"
- extracted_data[bag_count]: "40"
- confidence_score: "95.5"
```

**Response:**
```json
{
  "success": true,
  "message": "Bill data saved successfully",
  "data": {
    "session_id": "uuid",
    "document_type": "BILL",
    "saved_fields": ["supplier_name", "vehicle_number", "product_name"]
  }
}
```

##### Save 9-Hour Data
```http
POST /api/v1/ocr/save/nine-hour/
Authorization: Bearer <access_token>
Content-Type: application/x-www-form-urlencoded

Form Data:
- session_id: "uuid"
- extracted_data[supplier_name]: "ABC Trading Company"
- extracted_data[receiver_name]: "XYZ Industries"
- extracted_data[rate]: "2500"
- extracted_data[total_amount]: "250000"
- extracted_data[weight]: "1000"
- confidence_score: "92.0"
```

##### Save Gate Pass Data
```http
POST /api/v1/ocr/save/gate-pass/
Authorization: Bearer <access_token>
Content-Type: application/x-www-form-urlencoded

Form Data:
- session_id: "uuid"
- extracted_data[supplier_name]: "ABC Trading Company"
- extracted_data[receiver_name]: "XYZ Industries"
- extracted_data[rate]: "2500"
- extracted_data[total_amount]: "250000"
- extracted_data[weight]: "1000"
- extracted_data[product_name]: "Wheat"
- confidence_score: "88.5"
```

##### Save Anuyog Patra Data
```http
POST /api/v1/ocr/save/anuyog-patra/
Authorization: Bearer <access_token>
Content-Type: application/x-www-form-urlencoded

Form Data:
- session_id: "uuid"
- extracted_data[supplier_name]: "ABC Trading Company"
- extracted_data[receiver_name]: "XYZ Industries"
- extracted_data[rate]: "2500"
- extracted_data[total_amount]: "250000"
- extracted_data[weight]: "1000"
- extracted_data[product_name]: "Wheat"
- confidence_score: "90.0"
```

#### Document Processing

##### Compare Documents
```http
POST /api/v1/ocr/compare-documents/
Authorization: Bearer <access_token>
Content-Type: application/x-www-form-urlencoded

Form Data:
- session_id: "uuid"
```

**Response:**
```json
{
  "success": true,
  "message": "Document comparison completed successfully",
  "data": {
    "validated_by": "user-uuid",
    "validated_at": "2024-01-15T10:30:00Z",
    "validation_status": "SUCCESS",
    "extracted_data": {
      "supplier_name": "ABC Trading Company",
      "receiver_name": "XYZ Industries",
      "product_name": "Wheat",
      "vehicle_number": "UP32AB1234",
      "rate": 2500.0,
      "quantity": 1000.0,
      "bag_count": "40",
      "value_of_supply": 250000.0,
      "nine_hour_weight": 1000.0,
      "nine_hour_rate": 2500.0,
      "nine_hour_total": 250000.0,
      "gate_pass_weight": 1000.0,
      "gate_pass_rate": 2500.0,
      "gate_pass_total": 250000.0,
      "is_up_vehicle": true
    },
    "weight_bridge_data": {
      "vehicle_no": "UP32AB1234",
      "supplier_name": "ABC Trading Company",
      "supplier_id": "uuid",
      "product_name": "Wheat",
      "rate": 2500.0,
      "bag_quantity": "40",
      "total_amt": 250000.0,
      "session_id": "uuid",
      "is_up_vehicle": true,
      "documents_processed": ["BILL", "NINE_HOUR", "GATE_PASS"]
    },
    "validation_errors": [],
    "warnings": []
  }
}
```

##### Finalize Weight Bridge Entry
```http
POST /api/v1/ocr/finalize-entry/
Authorization: Bearer <access_token>
Content-Type: application/x-www-form-urlencoded

Form Data:
- session_id: "uuid"
- gross_weight: "25000.0"
- tare_weight: "8000.0"
- supplier_id: "uuid"  // Optional - will auto-detect from supplier_name
```

**Response:**
```json
{
  "success": true,
  "message": "Weight bridge entry created successfully",
  "data": {
    "weight_bridge_entry_id": "uuid",
    "net_weight": 17000.0,
    "vehicle_no": "UP32AB1234",
    "supplier_name": "ABC Trading Company",
    "product_name": "Wheat",
    "total_amt": 250000.0,
    "bag_quantity": 40,
    "rate": 2500.0
  }
}
```

#### Error Responses

**Missing Required Documents:**
```json
{
  "success": false,
  "error": "Missing required documents: NINE_HOUR, GATE_PASS",
  "missing_documents": ["NINE_HOUR", "GATE_PASS"]
}
```

**Supplier Not Found:**
```json
{
  "success": false,
  "error": "Supplier \"Non-Existent Supplier XYZ\" not found in database. Please add this supplier first."
}
```

**Session Not Found:**
```json
{
  "success": false,
  "error": "Session not found"
}
```

**Validation Failed:**
```json
{
  "success": false,
  "error": "Document validation failed",
  "validation_errors": [
    "Vehicle number mismatch between documents",
    "Supplier name inconsistency"
  ]
}
```

#### Document Types and Requirements

**UP Vehicles (Vehicle numbers starting with UP):**
- Required: BILL, NINE_HOUR, GATE_PASS
- Optional: ANUYOG_PATRA

**Non-UP Vehicles:**
- Required: BILL, NINE_HOUR, GATE_PASS, ANUYOG_PATRA

#### Workflow

1. **Create Session** → Get session_id
2. **Scan Documents** → Extract data using OCR
3. **Validate Data** → Manually verify extracted information
4. **Save Data** → Store validated data in session
5. **Compare Documents** → Cross-validate all documents
6. **Finalize Entry** → Create weight bridge entry
