# Agra Rollers Backend API Documentation

## Overview
Complete API documentation for the Agra Rollers business management system with detailed request and response formats.

**Base URL**: `http://localhost:8000/api/v1/`

**Authentication**: JWT Bearer Token required for all endpoints except login
```
Authorization: Bearer <access_token>
```

---

## Table of Contents
1. [Authentication APIs](#authentication-apis)
2. [Users Management APIs](#users-management-apis)
3. [Suppliers Management APIs](#suppliers-management-apis)
4. [Products Management APIs](#products-management-apis)
5. [Purchase Orders Management APIs](#purchase-orders-management-apis)
6. [Order Items Management APIs](#order-items-management-apis)
7. [Error Responses](#error-responses)

---

# Authentication APIs

## 1. Login
**POST** `/users/auth/login/`

### Request Format
```json
{
    "email": "user@example.com",
    "password": "password123"
}
```

### Response Format
```json
{
    "access": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
    "refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
}
```

## 2. Refresh Token
**POST** `/users/auth/refresh/`

### Request Format
```json
{
    "refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
}
```

### Response Format
```json
{
    "access": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
}
```

---

# Users Management APIs

## 3. List Users
**GET** `/users/`

### Query Parameters
- `search` (optional): Search by name, email, or phone
- `role` (optional): Filter by user role
- `is_active` (optional): Filter by active status
- `ordering` (optional): Sort by field (-created_at for desc)
- `page` (optional): Page number for pagination

### Response Format
```json
{
    "success": true,
    "data": {
        "count": 10,
        "next": "http://localhost:8000/api/v1/users/?page=2",
        "previous": null,
        "results": [
            {
                "user_id": "123e4567-e89b-12d3-a456-426614174000",
                "name": "John Doe",
                "email": "john@example.com",
                "phone": "+919876543210",
                "role": "ADMIN",
                "is_active": true,
                "created_at": "2025-08-05T16:30:00+05:30",
                "updated_at": "2025-08-05T16:30:00+05:30"
            }
        ]
    }
}
```

## 4. Create User
**POST** `/users/`

### Request Format
```json
{
    "name": "John Doe",
    "email": "john@example.com",
    "phone": "+919876543210",
    "role": "DATA_ENTRY",
    "password": "secure_password123",
    "password_confirm": "secure_password123"
}
```

### Response Format
```json
{
    "success": true,
    "message": "User created successfully",
    "data": {
        "user_id": "123e4567-e89b-12d3-a456-426614174000",
        "name": "John Doe",
        "email": "john@example.com",
        "phone": "+919876543210",
        "role": "DATA_ENTRY",
        "is_active": true,
        "created_at": "2025-08-05T16:30:00+05:30",
        "updated_at": "2025-08-05T16:30:00+05:30"
    }
}
```

## 5. Get User Details
**GET** `/users/{user_id}/`

### Response Format
```json
{
    "success": true,
    "data": {
        "user_id": "123e4567-e89b-12d3-a456-426614174000",
        "name": "John Doe",
        "email": "john@example.com",
        "phone": "+919876543210",
        "role": "DATA_ENTRY",
        "is_active": true,
        "created_at": "2025-08-05T16:30:00+05:30",
        "updated_at": "2025-08-05T16:30:00+05:30"
    }
}
```

## 6. Update User
**PUT/PATCH** `/users/{user_id}/`

### Request Format
```json
{
    "name": "John Smith",
    "phone": "+919876543211"
}
```

### Response Format
```json
{
    "success": true,
    "message": "User updated successfully",
    "data": {
        "user_id": "123e4567-e89b-12d3-a456-426614174000",
        "name": "John Smith",
        "email": "john@example.com",
        "phone": "+919876543211",
        "role": "DATA_ENTRY",
        "is_active": true,
        "created_at": "2025-08-05T16:30:00+05:30",
        "updated_at": "2025-08-05T16:35:00+05:30"
    }
}
```

## 7. Change Password
**POST** `/users/{user_id}/change-password/`

### Request Format
```json
{
    "old_password": "current_password",
    "new_password": "new_secure_password123",
    "new_password_confirm": "new_secure_password123"
}
```

### Response Format
```json
{
    "success": true,
    "message": "Password changed successfully"
}
```

---

# Suppliers Management APIs

## 8. List Suppliers
**GET** `/suppliers/`

### Query Parameters
- `search` (optional): Search by name, license, GST, mandi, phone
- `mandi_samiti_name` (optional): Filter by mandi samiti
- `ordering` (optional): Sort by field (name, created_at)
- `page` (optional): Page number for pagination

### Response Format
```json
{
    "success": true,
    "data": {
        "count": 5,
        "next": null,
        "previous": null,
        "results": [
            {
                "supplier_id": "123e4567-e89b-12d3-a456-426614174000",
                "name": "ABC Grains Pvt Ltd",
                "license_no": "LIC001ABC",
                "gst_no": "01ABCDE1234F1Z5",
                "mandi_samiti_name": "Delhi Mandi Samiti",
                "address": "123 Main Street, Delhi, India",
                "phone": "9876543210",
                "created_at": "2025-08-05T16:30:00+05:30",
                "updated_at": "2025-08-05T16:30:00+05:30"
            }
        ]
    }
}
```

## 9. Create Supplier
**POST** `/suppliers/`

### Request Format
```json
{
    "name": "ABC Grains Pvt Ltd",
    "license_no": "LIC001ABC",
    "gst_no": "01ABCDE1234F1Z5",
    "mandi_samiti_name": "Delhi Mandi Samiti",
    "address": "123 Main Street, Delhi, India",
    "phone": "9876543210"
}
```

### Response Format
```json
{
    "success": true,
    "message": "Supplier created successfully",
    "data": {
        "supplier_id": "123e4567-e89b-12d3-a456-426614174000",
        "name": "ABC Grains Pvt Ltd",
        "license_no": "LIC001ABC",
        "gst_no": "01ABCDE1234F1Z5",
        "mandi_samiti_name": "Delhi Mandi Samiti",
        "address": "123 Main Street, Delhi, India",
        "phone": "9876543210",
        "created_at": "2025-08-05T16:30:00+05:30",
        "updated_at": "2025-08-05T16:30:00+05:30"
    }
}
```

## 10. Get Supplier Details
**GET** `/suppliers/{supplier_id}/`

### Response Format
```json
{
    "success": true,
    "data": {
        "supplier_id": "123e4567-e89b-12d3-a456-426614174000",
        "name": "ABC Grains Pvt Ltd",
        "license_no": "LIC001ABC",
        "gst_no": "01ABCDE1234F1Z5",
        "mandi_samiti_name": "Delhi Mandi Samiti",
        "address": "123 Main Street, Delhi, India",
        "phone": "9876543210",
        "created_at": "2025-08-05T16:30:00+05:30",
        "updated_at": "2025-08-05T16:30:00+05:30"
    }
}
```

## 11. Update Supplier
**PUT/PATCH** `/suppliers/{supplier_id}/`

### Request Format
```json
{
    "phone": "9876543999",
    "address": "Updated Address, 789 New Street, Delhi, India"
}
```

### Response Format
```json
{
    "success": true,
    "message": "Supplier updated successfully",
    "data": {
        "supplier_id": "123e4567-e89b-12d3-a456-426614174000",
        "name": "ABC Grains Pvt Ltd",
        "license_no": "LIC001ABC",
        "gst_no": "01ABCDE1234F1Z5",
        "mandi_samiti_name": "Delhi Mandi Samiti",
        "address": "Updated Address, 789 New Street, Delhi, India",
        "phone": "9876543999",
        "created_at": "2025-08-05T16:30:00+05:30",
        "updated_at": "2025-08-05T16:35:00+05:30"
    }
}
```

## 12. Suppliers Dropdown
**GET** `/suppliers/dropdown/`

### Response Format
```json
{
    "success": true,
    "data": [
        {
            "supplier_id": "123e4567-e89b-12d3-a456-426614174000",
            "name": "ABC Grains Pvt Ltd",
            "license_no": "LIC001ABC"
        },
        {
            "supplier_id": "456e7890-e89b-12d3-a456-426614174000",
            "name": "XYZ Trading Company",
            "license_no": "LIC002XYZ"
        }
    ]
}
```

## 13. Search Suppliers
**GET** `/suppliers/search/?q={search_term}`

### Query Parameters
- `q` (required): Search term

### Response Format
```json
{
    "success": true,
    "data": [
        {
            "supplier_id": "123e4567-e89b-12d3-a456-426614174000",
            "name": "ABC Grains Pvt Ltd",
            "license_no": "LIC001ABC",
            "gst_no": "01ABCDE1234F1Z5",
            "mandi_samiti_name": "Delhi Mandi Samiti",
            "address": "123 Main Street, Delhi, India",
            "phone": "9876543210",
            "created_at": "2025-08-05T16:30:00+05:30",
            "updated_at": "2025-08-05T16:30:00+05:30"
        }
    ],
    "query": "ABC",
    "count": 1
}
```

---

# Products Management APIs

## 14. List Products
**GET** `/products/`

### Query Parameters
- `search` (optional): Search by name, HSN code
- `hsn_code` (optional): Filter by HSN code
- `ordering` (optional): Sort by field (name, hsn_code, created_at)
- `page` (optional): Page number for pagination

### Response Format
```json
{
    "success": true,
    "data": {
        "count": 10,
        "next": null,
        "previous": null,
        "results": [
            {
                "product_id": "123e4567-e89b-12d3-a456-426614174000",
                "name": "Wheat Grade A",
                "hsn_code": "1001",
                "created_at": "2025-08-05T16:30:00+05:30",
                "updated_at": "2025-08-05T16:30:00+05:30"
            }
        ]
    }
}
```

## 15. Create Product
**POST** `/products/`

### Request Format
```json
{
    "name": "Wheat Grade A",
    "hsn_code": "1001"
}
```

### Response Format
```json
{
    "success": true,
    "message": "Product created successfully",
    "data": {
        "product_id": "123e4567-e89b-12d3-a456-426614174000",
        "name": "Wheat Grade A",
        "hsn_code": "1001",
        "created_at": "2025-08-05T16:30:00+05:30",
        "updated_at": "2025-08-05T16:30:00+05:30"
    }
}
```

## 16. Get Product Details
**GET** `/products/{product_id}/`

### Response Format
```json
{
    "success": true,
    "data": {
        "product_id": "123e4567-e89b-12d3-a456-426614174000",
        "name": "Wheat Grade A",
        "hsn_code": "1001",
        "created_at": "2025-08-05T16:30:00+05:30",
        "updated_at": "2025-08-05T16:30:00+05:30"
    }
}
```

## 17. Update Product
**PUT/PATCH** `/products/{product_id}/`

### Request Format
```json
{
    "name": "Wheat Premium Grade A",
    "hsn_code": "1001"
}
```

### Response Format
```json
{
    "success": true,
    "message": "Product updated successfully",
    "data": {
        "product_id": "123e4567-e89b-12d3-a456-426614174000",
        "name": "Wheat Premium Grade A",
        "hsn_code": "1001",
        "created_at": "2025-08-05T16:30:00+05:30",
        "updated_at": "2025-08-05T16:35:00+05:30"
    }
}
```

## 18. Products Dropdown
**GET** `/products/dropdown/`

### Response Format
```json
{
    "success": true,
    "data": [
        {
            "product_id": "123e4567-e89b-12d3-a456-426614174000",
            "name": "Wheat Grade A",
            "hsn_code": "1001"
        },
        {
            "product_id": "456e7890-e89b-12d3-a456-426614174000",
            "name": "Rice Basmati",
            "hsn_code": "1006"
        }
    ]
}
```

## 19. HSN Codes List
**GET** `/products/hsn-codes/`

### Response Format
```json
{
    "success": true,
    "data": [
        {
            "hsn_code": "1001",
            "count": 3
        },
        {
            "hsn_code": "1006",
            "count": 2
        }
    ]
}
```

## 20. Search Products
**GET** `/products/search/?q={search_term}`

### Query Parameters
- `q` (required): Search term

### Response Format
```json
{
    "success": true,
    "data": [
        {
            "product_id": "123e4567-e89b-12d3-a456-426614174000",
            "name": "Wheat Grade A",
            "hsn_code": "1001",
            "created_at": "2025-08-05T16:30:00+05:30",
            "updated_at": "2025-08-05T16:30:00+05:30"
        }
    ],
    "query": "wheat",
    "count": 1
}
```

---

# Purchase Orders Management APIs

## 21. List Purchase Orders
**GET** `/purchase-orders/`

### Query Parameters
- `search` (optional): Search by PO number, supplier name, license
- `status` (optional): Filter by status (OPEN, PARTIAL, CLOSED)
- `supplier` (optional): Filter by supplier ID
- `po_date` (optional): Filter by PO date
- `ordering` (optional): Sort by field (-po_date, delivery_date, total_amount)
- `page` (optional): Page number for pagination

### Response Format
```json
{
    "success": true,
    "data": {
        "count": 5,
        "next": null,
        "previous": null,
        "results": [
            {
                "po_id": "123e4567-e89b-12d3-a456-426614174000",
                "po_no": "PO001",
                "supplier_name": "ABC Grains Pvt Ltd",
                "po_date": "2025-08-01",
                "delivery_date": "2025-08-15",
                "status": "OPEN",
                "total_quantity": "150.00",
                "total_amount": "4337.50",
                "items_count": 2,
                "created_at": "2025-08-05T16:30:00+05:30"
            }
        ],
        "stats": {
            "total_pos": 5,
            "open_pos": 3,
            "partial_pos": 1,
            "closed_pos": 1,
            "total_amount": "21687.50"
        }
    }
}
```

## 22. Create Purchase Order
**POST** `/purchase-orders/`

### Request Format
```json
{
    "po_no": "PO001",
    "supplier": "123e4567-e89b-12d3-a456-426614174000",
    "po_date": "2025-08-01",
    "delivery_date": "2025-08-15",
    "order_items": [
        {
            "product": "456e7890-e89b-12d3-a456-426614174000",
            "quantity": 100.00,
            "rate": 25.50
        },
        {
            "product": "789e0123-e89b-12d3-a456-426614174000",
            "quantity": 50.00,
            "rate": 35.75
        }
    ]
}
```

### Response Format
```json
{
    "success": true,
    "message": "Purchase order created successfully",
    "data": {
        "po_id": "123e4567-e89b-12d3-a456-426614174000",
        "po_no": "PO001",
        "supplier": "123e4567-e89b-12d3-a456-426614174000",
        "supplier_name": "ABC Grains Pvt Ltd",
        "supplier_license": "LIC001ABC",
        "created_by": "456e7890-e89b-12d3-a456-426614174000",
        "created_by_name": "Admin User",
        "po_date": "2025-08-01",
        "delivery_date": "2025-08-15",
        "status": "OPEN",
        "total_quantity": "150.00",
        "total_amount": "4337.50",
        "order_items": [
            {
                "order_item_id": "abc12345-e89b-12d3-a456-426614174000",
                "product": "456e7890-e89b-12d3-a456-426614174000",
                "product_name": "Wheat Grade A",
                "product_hsn_code": "1001",
                "quantity": "100.00",
                "rate": "25.50",
                "total_value": "2550.00",
                "created_at": "2025-08-05T16:30:00+05:30",
                "updated_at": "2025-08-05T16:30:00+05:30"
            },
            {
                "order_item_id": "def67890-e89b-12d3-a456-426614174000",
                "product": "789e0123-e89b-12d3-a456-426614174000",
                "product_name": "Rice Basmati",
                "product_hsn_code": "1006",
                "quantity": "50.00",
                "rate": "35.75",
                "total_value": "1787.50",
                "created_at": "2025-08-05T16:30:00+05:30",
                "updated_at": "2025-08-05T16:30:00+05:30"
            }
        ],
        "deductions": null,
        "created_at": "2025-08-05T16:30:00+05:30",
        "updated_at": "2025-08-05T16:30:00+05:30"
    }
}
```

## 23. Get Purchase Order Details
**GET** `/purchase-orders/{po_id}/`

### Response Format
```json
{
    "success": true,
    "data": {
        "po_id": "123e4567-e89b-12d3-a456-426614174000",
        "po_no": "PO001",
        "supplier": "123e4567-e89b-12d3-a456-426614174000",
        "supplier_name": "ABC Grains Pvt Ltd",
        "supplier_license": "LIC001ABC",
        "created_by": "456e7890-e89b-12d3-a456-426614174000",
        "created_by_name": "Admin User",
        "po_date": "2025-08-01",
        "delivery_date": "2025-08-15",
        "status": "OPEN",
        "total_quantity": "150.00",
        "total_amount": "4337.50",
        "order_items": [
            {
                "order_item_id": "abc12345-e89b-12d3-a456-426614174000",
                "product": "456e7890-e89b-12d3-a456-426614174000",
                "product_name": "Wheat Grade A",
                "product_hsn_code": "1001",
                "quantity": "100.00",
                "rate": "25.50",
                "total_value": "2550.00",
                "created_at": "2025-08-05T16:30:00+05:30",
                "updated_at": "2025-08-05T16:30:00+05:30"
            }
        ],
        "deductions": null,
        "created_at": "2025-08-05T16:30:00+05:30",
        "updated_at": "2025-08-05T16:30:00+05:30"
    }
}
```

## 24. Update Purchase Order
**PUT/PATCH** `/purchase-orders/{po_id}/`

### Request Format
```json
{
    "delivery_date": "2025-08-20",
    "status": "PARTIAL"
}
```

### Response Format
```json
{
    "success": true,
    "message": "Purchase order updated successfully",
    "data": {
        // ... same structure as get PO details
    }
}
```

## 25. Update PO Status
**PATCH** `/purchase-orders/{po_id}/status/`

### Request Format
```json
{
    "status": "PARTIAL"
}
```

### Response Format
```json
{
    "success": true,
    "message": "Purchase order status updated to PARTIAL",
    "data": {
        "po_id": "123e4567-e89b-12d3-a456-426614174000",
        "po_no": "PO001",
        "status": "PARTIAL"
    }
}
```

## 26. Get PO Status Info
**GET** `/purchase-orders/{po_id}/status-info/`

### Response Format
```json
{
    "success": true,
    "data": {
        "po_id": "123e4567-e89b-12d3-a456-426614174000",
        "po_no": "PO001",
        "status": "PARTIAL",
        "total_quantity": "150.00",
        "delivered_quantity": "75.00",
        "pending_quantity": "75.00",
        "total_amount": "4337.50"
    }
}
```

## 27. Send PO to Supplier
**POST** `/purchase-orders/{po_id}/send-to-supplier/`

### Request Format
```json
{
    "email": "supplier@example.com",
    "phone": "9876543210",
    "message": "Please review the attached purchase order."
}
```

### Response Format
```json
{
    "success": true,
    "message": "Purchase order PO001 sent to supplier ABC Grains Pvt Ltd",
    "data": {
        "po_no": "PO001",
        "supplier": "ABC Grains Pvt Ltd",
        "notification_method": "email",
        "sent_at": "2025-08-05T16:35:00+05:30"
    }
}
```

## 28. Get PO Items
**GET** `/purchase-orders/{po_id}/items/`

### Response Format
```json
{
    "success": true,
    "data": [
        {
            "order_item_id": "abc12345-e89b-12d3-a456-426614174000",
            "product": "456e7890-e89b-12d3-a456-426614174000",
            "product_name": "Wheat Grade A",
            "product_hsn_code": "1001",
            "quantity": "100.00",
            "rate": "25.50",
            "total_value": "2550.00",
            "created_at": "2025-08-05T16:30:00+05:30",
            "updated_at": "2025-08-05T16:30:00+05:30"
        }
    ]
}
```

## 29. Add Item to PO
**POST** `/purchase-orders/{po_id}/items/`

### Request Format
```json
{
    "product": "789e0123-e89b-12d3-a456-426614174000",
    "quantity": 75.00,
    "rate": 22.25
}
```

### Response Format
```json
{
    "success": true,
    "message": "Order item added successfully",
    "data": {
        "order_item_id": "xyz78901-e89b-12d3-a456-426614174000",
        "product": "789e0123-e89b-12d3-a456-426614174000",
        "product_name": "Corn Yellow",
        "product_hsn_code": "1005",
        "quantity": "75.00",
        "rate": "22.25",
        "total_value": "1668.75",
        "created_at": "2025-08-05T16:35:00+05:30",
        "updated_at": "2025-08-05T16:35:00+05:30"
    }
}
```

---

# Order Items Management APIs

## 30. List Order Items
**GET** `/order-items/`

### Query Parameters
- `search` (optional): Search by PO number, product name, HSN code, supplier
- `po__status` (optional): Filter by PO status
- `po__supplier` (optional): Filter by supplier ID
- `product` (optional): Filter by product ID
- `po__po_date` (optional): Filter by PO date
- `ordering` (optional): Sort by field (-created_at, quantity, rate, total_value)
- `page` (optional): Page number for pagination

### Response Format
```json
{
    "success": true,
    "data": {
        "count": 25,
        "next": "http://localhost:8000/api/v1/order-items/?page=2",
        "previous": null,
        "results": [
            {
                "order_item_id": "abc12345-e89b-12d3-a456-426614174000",
                "po_no": "PO001",
                "supplier_name": "ABC Grains Pvt Ltd",
                "product_name": "Wheat Grade A",
                "quantity": "100.00",
                "rate": "25.50",
                "total_value": "2550.00",
                "created_at": "2025-08-05T16:30:00+05:30"
            }
        ],
        "stats": {
            "total_items": 25,
            "total_quantity": "2500.00",
            "total_value": "65000.00",
            "avg_rate": "26.00"
        }
    }
}
```

## 31. Create Order Item
**POST** `/order-items/`

### Request Format
```json
{
    "po": "123e4567-e89b-12d3-a456-426614174000",
    "product": "456e7890-e89b-12d3-a456-426614174000",
    "quantity": 50.00,
    "rate": 28.75
}
```

### Response Format
```json
{
    "success": true,
    "message": "Order item created successfully",
    "data": {
        "order_item_id": "new12345-e89b-12d3-a456-426614174000",
        "po": "123e4567-e89b-12d3-a456-426614174000",
        "po_no": "PO002",
        "supplier_name": "ABC Grains Pvt Ltd",
        "po_status": "OPEN",
        "po_date": "2025-08-02",
        "product": "456e7890-e89b-12d3-a456-426614174000",
        "product_name": "Wheat Grade A",
        "product_hsn_code": "1001",
        "quantity": "50.00",
        "rate": "28.75",
        "total_value": "1437.50",
        "created_at": "2025-08-05T16:35:00+05:30",
        "updated_at": "2025-08-05T16:35:00+05:30"
    }
}
```

## 32. Get Order Item Details
**GET** `/order-items/{item_id}/`

### Response Format
```json
{
    "success": true,
    "data": {
        "order_item_id": "abc12345-e89b-12d3-a456-426614174000",
        "po": "123e4567-e89b-12d3-a456-426614174000",
        "po_no": "PO001",
        "supplier_name": "ABC Grains Pvt Ltd",
        "po_status": "OPEN",
        "po_date": "2025-08-01",
        "product": "456e7890-e89b-12d3-a456-426614174000",
        "product_name": "Wheat Grade A",
        "product_hsn_code": "1001",
        "quantity": "100.00",
        "rate": "25.50",
        "total_value": "2550.00",
        "created_at": "2025-08-05T16:30:00+05:30",
        "updated_at": "2025-08-05T16:30:00+05:30"
    }
}
```

## 33. Update Order Item
**PUT/PATCH** `/order-items/{item_id}/`

### Request Format
```json
{
    "quantity": 120.00,
    "rate": 26.00
}
```

### Response Format
```json
{
    "success": true,
    "message": "Order item updated successfully",
    "data": {
        // ... same structure as get order item details with updated values
        "quantity": "120.00",
        "rate": "26.00",
        "total_value": "3120.00"
    }
}
```

## 34. Order Items Analytics
**GET** `/order-items/analytics/`

### Response Format
```json
{
    "success": true,
    "data": {
        "total_items": 25,
        "total_quantity": "2500.00",
        "total_value": "65000.00",
        "avg_rate": "26.00",
        "unique_products": 8,
        "unique_suppliers": 5,
        "by_status": {
            "OPEN": 15,
            "PARTIAL": 8,
            "CLOSED": 2
        },
        "by_product": [
            {
                "product__name": "Wheat Grade A",
                "total_quantity": "800.00",
                "total_value": "20800.00",
                "items_count": 8
            },
            {
                "product__name": "Rice Basmati",
                "total_quantity": "600.00",
                "total_value": "22200.00",
                "items_count": 6
            }
        ],
        "by_supplier": [
            {
                "po__supplier__name": "ABC Grains Pvt Ltd",
                "total_value": "35000.00",
                "total_quantity": "1200.00",
                "items_count": 12
            },
            {
                "po__supplier__name": "XYZ Trading Company",
                "total_value": "30000.00",
                "total_quantity": "1300.00",
                "items_count": 13
            }
        ]
    }
}
```

## 35. Bulk Update Order Items
**POST** `/order-items/bulk-update/`

### Request Format
```json
{
    "items": [
        {
            "order_item_id": "abc12345-e89b-12d3-a456-426614174000",
            "quantity": 110.00,
            "rate": 26.50
        },
        {
            "order_item_id": "def67890-e89b-12d3-a456-426614174000",
            "quantity": 55.00
        }
    ]
}
```

### Response Format
```json
{
    "success": true,
    "message": "Updated 2 items successfully",
    "data": {
        "updated_items": [
            "abc12345-e89b-12d3-a456-426614174000",
            "def67890-e89b-12d3-a456-426614174000"
        ],
        "errors": []
    }
}
```

## 36. Get Items by Product
**GET** `/order-items/by-product/{product_id}/`

### Response Format
```json
{
    "success": true,
    "data": [
        {
            "order_item_id": "abc12345-e89b-12d3-a456-426614174000",
            "po_no": "PO001",
            "supplier_name": "ABC Grains Pvt Ltd",
            "product_name": "Wheat Grade A",
            "quantity": "100.00",
            "rate": "25.50",
            "total_value": "2550.00",
            "created_at": "2025-08-05T16:30:00+05:30"
        }
    ]
}
```

## 37. Get Items by Supplier
**GET** `/order-items/by-supplier/{supplier_id}/`

### Response Format
```json
{
    "success": true,
    "data": [
        {
            "order_item_id": "abc12345-e89b-12d3-a456-426614174000",
            "po_no": "PO001",
            "supplier_name": "ABC Grains Pvt Ltd",
            "product_name": "Wheat Grade A",
            "quantity": "100.00",
            "rate": "25.50",
            "total_value": "2550.00",
            "created_at": "2025-08-05T16:30:00+05:30"
        }
    ]
}
```

## 38. Get Pending Items
**GET** `/order-items/pending/`

### Response Format
```json
{
    "success": true,
    "data": {
        "count": 15,
        "next": null,
        "previous": null,
        "results": [
            {
                "order_item_id": "abc12345-e89b-12d3-a456-426614174000",
                "po_no": "PO001",
                "supplier_name": "ABC Grains Pvt Ltd",
                "product_name": "Wheat Grade A",
                "quantity": "100.00",
                "rate": "25.50",
                "total_value": "2550.00",
                "created_at": "2025-08-05T16:30:00+05:30"
            }
        ]
    }
}
```

---

# Error Responses

## Standard Error Format
All error responses follow this format:

```json
{
    "success": false,
    "error": {
        "message": "Error description",
        "details": {
            "field_name": ["Field-specific error message"]
        }
    }
}
```

## HTTP Status Codes

| Status Code | Description | When Used |
|-------------|-------------|-----------|
| 200 | OK | Successful GET, PUT, PATCH requests |
| 201 | Created | Successful POST requests |
| 204 | No Content | Successful DELETE requests |
| 400 | Bad Request | Invalid request data, validation errors |
| 401 | Unauthorized | Authentication required or invalid token |
| 403 | Forbidden | Insufficient permissions |
| 404 | Not Found | Resource not found |
| 405 | Method Not Allowed | HTTP method not supported for endpoint |
| 500 | Internal Server Error | Server error |

## Common Error Examples

### 400 Bad Request - Validation Error
```json
{
    "success": false,
    "error": {
        "message": "Validation failed",
        "details": {
            "name": ["This field is required."],
            "email": ["Enter a valid email address."]
        }
    }
}
```

### 401 Unauthorized
```json
{
    "success": false,
    "error": {
        "message": "Authentication credentials were not provided.",
        "details": {}
    }
}
```

### 404 Not Found
```json
{
    "success": false,
    "error": {
        "message": "Not found.",
        "details": {}
    }
}
```

### 403 Forbidden
```json
{
    "success": false,
    "error": {
        "message": "You do not have permission to perform this action.",
        "details": {}
    }
}
```

---

## Summary

- **Total Endpoints**: 38
- **Authentication**: JWT Bearer Token
- **Response Format**: Consistent JSON with success flag
- **Pagination**: Standard Django REST Framework pagination
- **Search**: Full-text search across relevant fields
- **Filtering**: Field-based filtering with query parameters
- **Validation**: Comprehensive input validation with detailed error messages

All endpoints are production-ready with proper error handling, validation, and security measures.