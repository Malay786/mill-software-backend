# Agra Rollers Backend - Comprehensive REST API Endpoints

## Overview
This document outlines all REST API endpoints required for the Agra Rollers business management system based on the PRD requirements and database schema.

## Base URL
```
http://localhost:8000/api/v1/
```

---

## 1. Authentication & User Management (✅ IMPLEMENTED)

### Authentication
| Method | Endpoint | Description | Status |
|--------|----------|-------------|--------|
| POST | `/users/auth/login/` | Login and get JWT tokens | ✅ Done |
| POST | `/users/auth/refresh/` | Refresh JWT access token | ✅ Done |

### User Management
| Method | Endpoint | Description | Permission | Status |
|--------|----------|-------------|------------|--------|
| GET | `/users/` | List all users | Authenticated | ✅ Done |
| POST | `/users/` | Create new user | Admin only | ✅ Done |
| GET | `/users/{user_id}/` | Get user details | Authenticated | ✅ Done |
| PUT | `/users/{user_id}/` | Update user (full) | Admin or self | ✅ Done |
| PATCH | `/users/{user_id}/` | Update user (partial) | Admin or self | ✅ Done |
| DELETE | `/users/{user_id}/` | Delete user (soft delete) | Admin only | ✅ Done |
| POST | `/users/{user_id}/change-password/` | Change user password | Admin or self | ✅ Done |
| POST | `/users/{user_id}/activate/` | Activate user account | Admin only | ✅ Done |
| POST | `/users/{user_id}/deactivate/` | Deactivate user account | Admin only | ✅ Done |

---

## 2. Suppliers Management (🔄 TO IMPLEMENT)

| Method | Endpoint | Description | Permission | Status |
|--------|----------|-------------|------------|--------|
| GET | `/suppliers/` | List all suppliers with pagination, search & filters | Authenticated | 🔄 Pending |
| POST | `/suppliers/` | Create new supplier | Admin/Supervisor | 🔄 Pending |
| GET | `/suppliers/{supplier_id}/` | Get supplier details | Authenticated | 🔄 Pending |
| PUT | `/suppliers/{supplier_id}/` | Update supplier (full) | Admin/Supervisor | 🔄 Pending |
| PATCH | `/suppliers/{supplier_id}/` | Update supplier (partial) | Admin/Supervisor | 🔄 Pending |
| DELETE | `/suppliers/{supplier_id}/` | Delete supplier (soft delete) | Admin only | 🔄 Pending |
| GET | `/suppliers/search/` | Search suppliers by name/license/gst | Authenticated | 🔄 Pending |
| GET | `/suppliers/dropdown/` | Get suppliers for dropdown (id, name) | Authenticated | 🔄 Pending |

### Supplier Fields
```json
{
  "supplier_id": "uuid",
  "name": "string",
  "license_no": "string",
  "gst_no": "string",
  "mandi_samiti_name": "string",
  "address": "text",
  "phone": "string",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

---

## 3. Products Management (🔄 TO IMPLEMENT)

| Method | Endpoint | Description | Permission | Status |
|--------|----------|-------------|------------|--------|
| GET | `/products/` | List all products with pagination & search | Authenticated | 🔄 Pending |
| POST | `/products/` | Create new product | Admin/Supervisor | 🔄 Pending |
| GET | `/products/{product_id}/` | Get product details | Authenticated | 🔄 Pending |
| PUT | `/products/{product_id}/` | Update product (full) | Admin/Supervisor | 🔄 Pending |
| PATCH | `/products/{product_id}/` | Update product (partial) | Admin/Supervisor | 🔄 Pending |
| DELETE | `/products/{product_id}/` | Delete product (soft delete) | Admin only | 🔄 Pending |
| GET | `/products/dropdown/` | Get products for dropdown (id, name, hsn_code) | Authenticated | 🔄 Pending |
| GET | `/products/hsn-codes/` | Get unique HSN codes for dropdown | Authenticated | 🔄 Pending |

---

## 4. Purchase Orders Management (🔄 TO IMPLEMENT)

| Method | Endpoint | Description | Permission | Status |
|--------|----------|-------------|------------|--------|
| GET | `/purchase-orders/` | List all POs with filters & pagination | Authenticated | 🔄 Pending |
| POST | `/purchase-orders/` | Create new purchase order | Admin/Supervisor | 🔄 Pending |
| GET | `/purchase-orders/{po_id}/` | Get PO details with items | Authenticated | 🔄 Pending |
| PUT | `/purchase-orders/{po_id}/` | Update PO (full) | Admin/Supervisor | 🔄 Pending |
| PATCH | `/purchase-orders/{po_id}/` | Update PO (partial) | Admin/Supervisor | 🔄 Pending |
| DELETE | `/purchase-orders/{po_id}/` | Delete PO (soft delete) | Admin only | 🔄 Pending |
| POST | `/purchase-orders/{po_id}/send-to-supplier/` | Send PO details to supplier | Admin/Supervisor | 🔄 Pending |
| GET | `/purchase-orders/{po_id}/status/` | Get PO status and quantities | Authenticated | 🔄 Pending |
| PATCH | `/purchase-orders/{po_id}/status/` | Update PO status | Admin/Supervisor | 🔄 Pending |

### Purchase Order Items
| Method | Endpoint | Description | Permission | Status |
|--------|----------|-------------|------------|--------|
| GET | `/purchase-orders/{po_id}/items/` | Get all items for a PO | Authenticated | 🔄 Pending |
| POST | `/purchase-orders/{po_id}/items/` | Add item to PO | Admin/Supervisor | 🔄 Pending |
| PUT | `/purchase-orders/{po_id}/items/{item_id}/` | Update PO item | Admin/Supervisor | 🔄 Pending |
| DELETE | `/purchase-orders/{po_id}/items/{item_id}/` | Remove item from PO | Admin/Supervisor | 🔄 Pending |

---

## 5. Document Scanning & OCR (🔄 TO IMPLEMENT)

### Bill Scanning (Page 1)
| Method | Endpoint | Description | Permission | Status |
|--------|----------|-------------|------------|--------|
| POST | `/documents/scan/bill/` | Scan and extract bill data | Data Entry | 🔄 Pending |
| POST | `/documents/validate/bill/` | Validate extracted bill data | Data Entry | 🔄 Pending |
| POST | `/documents/save/bill/` | Temporarily save bill data | Data Entry | 🔄 Pending |

### 9-Hour Document Scanning (Page 2)
| Method | Endpoint | Description | Permission | Status |
|--------|----------|-------------|------------|--------|
| POST | `/documents/scan/nine-hour/` | Scan and extract 9-hour data | Data Entry | 🔄 Pending |
| POST | `/documents/validate/nine-hour/` | Validate extracted 9-hour data | Data Entry | 🔄 Pending |
| POST | `/documents/save/nine-hour/` | Temporarily save 9-hour data | Data Entry | 🔄 Pending |

### Gate Pass Scanning (Page 3)
| Method | Endpoint | Description | Permission | Status |
|--------|----------|-------------|------------|--------|
| POST | `/documents/scan/gate-pass/` | Scan and extract gate pass data | Data Entry | 🔄 Pending |
| POST | `/documents/validate/gate-pass/` | Validate extracted gate pass data | Data Entry | 🔄 Pending |
| POST | `/documents/save/gate-pass/` | Temporarily save gate pass data | Data Entry | 🔄 Pending |

### Anuyog Patra Scanning (Page 4)
| Method | Endpoint | Description | Permission | Status |
|--------|----------|-------------|------------|--------|
| POST | `/documents/scan/anuyog-patra/` | Scan and extract anuyog patra data | Data Entry | 🔄 Pending |
| POST | `/documents/validate/anuyog-patra/` | Validate extracted anuyog patra data | Data Entry | 🔄 Pending |
| POST | `/documents/save/anuyog-patra/` | Temporarily save anuyog patra data | Data Entry | 🔄 Pending |

### Document Session Management
| Method | Endpoint | Description | Permission | Status |
|--------|----------|-------------|------------|--------|
| GET | `/documents/sessions/` | Get active document sessions | Data Entry | 🔄 Pending |
| GET | `/documents/sessions/{session_id}/` | Get session details | Data Entry | 🔄 Pending |
| DELETE | `/documents/sessions/{session_id}/` | Discard document session | Data Entry | 🔄 Pending |

---

## 6. Weight Bridge Operations (🔄 TO IMPLEMENT)

| Method | Endpoint | Description | Permission | Status |
|--------|----------|-------------|------------|--------|
| GET | `/weight-bridge/entries/` | List weight bridge entries | Weight Operator | 🔄 Pending |
| POST | `/weight-bridge/entries/` | Create new weight entry | Weight Operator | 🔄 Pending |
| GET | `/weight-bridge/entries/{entry_id}/` | Get weight entry details | Weight Operator | 🔄 Pending |
| PUT | `/weight-bridge/entries/{entry_id}/` | Update weight entry | Weight Operator | 🔄 Pending |
| PATCH | `/weight-bridge/entries/{entry_id}/` | Update weight entry (partial) | Weight Operator | 🔄 Pending |
| DELETE | `/weight-bridge/entries/{entry_id}/` | Delete weight entry | Admin only | 🔄 Pending |
| GET | `/weight-bridge/entries/by-vehicle/{vehicle_no}/` | Get entries by vehicle number | Weight Operator | 🔄 Pending |
| GET | `/weight-bridge/entries/today/` | Get today's weight entries | Weight Operator | 🔄 Pending |

### Weight Bridge Report & Comparison (Page 5)
| Method | Endpoint | Description | Permission | Status |
|--------|----------|-------------|------------|--------|
| POST | `/weight-bridge/compare-documents/` | Compare all scanned documents | Weight Operator | 🔄 Pending |
| GET | `/weight-bridge/comparison-report/{session_id}/` | Get comparison report | Weight Operator | 🔄 Pending |
| POST | `/weight-bridge/finalize-entry/` | Finalize and save weight bridge entry | Weight Operator | 🔄 Pending |
| POST | `/weight-bridge/discard-session/` | Discard comparison session | Weight Operator | 🔄 Pending |

---

## 7. Quality Assurance & Deductions (🔄 TO IMPLEMENT)

### Variable Purchase Quality Assurance - Worker Panel (Page 6)
| Method | Endpoint | Description | Permission | Status |
|--------|----------|-------------|------------|--------|
| GET | `/quality-assurance/daily-orders/` | Get orders for quality assessment | Data Entry | 🔄 Pending |
| GET | `/quality-assurance/orders/{order_id}/` | Get order details for QA | Data Entry | 🔄 Pending |
| POST | `/quality-assurance/orders/{order_id}/assessment/` | Submit quality assessment | Data Entry | 🔄 Pending |
| PUT | `/quality-assurance/orders/{order_id}/assessment/` | Update quality assessment | Data Entry | 🔄 Pending |
| GET | `/quality-assurance/assessments/` | List quality assessments | Data Entry | 🔄 Pending |

### Deductions - Admin Panel (Page 7)
| Method | Endpoint | Description | Permission | Status |
|--------|----------|-------------|------------|--------|
| GET | `/deductions/daily-orders/` | Get orders with QA data for deductions | Admin | 🔄 Pending |
| GET | `/deductions/orders/{order_id}/` | Get order QA data for deduction entry | Admin | 🔄 Pending |
| POST | `/deductions/orders/{order_id}/` | Add deductions for order | Admin | 🔄 Pending |
| PUT | `/deductions/orders/{order_id}/` | Update deductions for order | Admin | 🔄 Pending |
| GET | `/deductions/` | List all deductions | Admin/Accountant | 🔄 Pending |
| GET | `/deductions/{deduction_id}/` | Get deduction details | Admin/Accountant | 🔄 Pending |

---

## 8. Daily Reports & Order Management (🔄 TO IMPLEMENT)

### Daily Order Report (Page 8)
| Method | Endpoint | Description | Permission | Status |
|--------|----------|-------------|------------|--------|
| GET | `/reports/daily-orders/` | Get daily order report with calculations | Supervisor/Admin | 🔄 Pending |
| GET | `/reports/daily-orders/{date}/` | Get specific date order report | Supervisor/Admin | 🔄 Pending |
| GET | `/reports/daily-summary/{date}/` | Get daily cumulative summary | Supervisor/Admin | 🔄 Pending |
| POST | `/reports/orders/{order_id}/match-po/` | Match order with PO | Supervisor/Admin | 🔄 Pending |
| GET | `/reports/orders/{order_id}/calculations/` | Get order calculations with deductions | Supervisor/Admin | 🔄 Pending |

### Comparison Report (Page 9)
| Method | Endpoint | Description | Permission | Status |
|--------|----------|-------------|------------|--------|
| GET | `/reports/comparison/{order_id}/` | Get order vs PO comparison | Supervisor/Admin | 🔄 Pending |
| POST | `/reports/comparison/{order_id}/approve/` | Approve order after comparison | Supervisor/Admin | 🔄 Pending |
| POST | `/reports/comparison/{order_id}/price-adjustment/` | Submit price adjustment for excess quantity | Supervisor/Admin | 🔄 Pending |
| GET | `/reports/orders/{order_id}/bill/` | Get original bill for order | Supervisor/Admin | 🔄 Pending |

---

## 9. Master Data & Dropdown APIs (🔄 TO IMPLEMENT)

### Dropdown APIs for Forms
| Method | Endpoint | Description | Permission | Status |
|--------|----------|-------------|------------|--------|
| GET | `/master-data/suppliers/dropdown/` | Get suppliers dropdown | Authenticated | 🔄 Pending |
| GET | `/master-data/products/dropdown/` | Get products dropdown | Authenticated | 🔄 Pending |
| GET | `/master-data/hsn-codes/dropdown/` | Get HSN codes dropdown | Authenticated | 🔄 Pending |
| GET | `/master-data/gst-numbers/dropdown/` | Get GST numbers dropdown | Authenticated | 🔄 Pending |
| GET | `/master-data/mandi-licenses/dropdown/` | Get mandi licenses dropdown | Authenticated | 🔄 Pending |

### Master Data Management
| Method | Endpoint | Description | Permission | Status |
|--------|----------|-------------|------------|--------|
| POST | `/master-data/suppliers/` | Add new supplier to master | Admin/Supervisor | 🔄 Pending |
| POST | `/master-data/hsn-codes/` | Add new HSN code | Admin/Supervisor | 🔄 Pending |
| POST | `/master-data/gst-numbers/` | Add new GST number | Admin/Supervisor | 🔄 Pending |
| POST | `/master-data/mandi-licenses/` | Add new mandi license | Admin/Supervisor | 🔄 Pending |

### Validation APIs
| Method | Endpoint | Description | Permission | Status |
|--------|----------|-------------|------------|--------|
| POST | `/validation/receiver-name/` | Validate receiver name against Agra Roller | Authenticated | 🔄 Pending |
| POST | `/validation/receiver-gst/` | Validate receiver GST against Agra Roller | Authenticated | 🔄 Pending |
| POST | `/validation/mandi-license/` | Validate mandi license | Authenticated | 🔄 Pending |

---

## 10. Search & Filter APIs (🔄 TO IMPLEMENT)

| Method | Endpoint | Description | Permission | Status |
|--------|----------|-------------|------------|--------|
| GET | `/search/suppliers/` | Search suppliers by name, license, GST | Authenticated | 🔄 Pending |
| GET | `/search/products/` | Search products by name, HSN code | Authenticated | 🔄 Pending |
| GET | `/search/purchase-orders/` | Search POs by number, supplier, date | Authenticated | 🔄 Pending |
| GET | `/search/weight-entries/` | Search weight entries by vehicle, date | Authenticated | 🔄 Pending |
| GET | `/search/global/` | Global search across all entities | Authenticated | 🔄 Pending |

---

## 11. Dashboard & Analytics (🔄 TO IMPLEMENT)

| Method | Endpoint | Description | Permission | Status |
|--------|----------|-------------|------------|--------|
| GET | `/dashboard/stats/` | Get dashboard statistics | Authenticated | 🔄 Pending |
| GET | `/analytics/daily-summary/` | Get daily operations summary | Supervisor/Admin | 🔄 Pending |
| GET | `/analytics/monthly-summary/` | Get monthly operations summary | Admin | 🔄 Pending |
| GET | `/analytics/supplier-performance/` | Get supplier performance metrics | Admin | 🔄 Pending |
| GET | `/analytics/weight-trends/` | Get weight bridge trends | Weight Operator | 🔄 Pending |

---

## 12. File Upload & Management (🔄 TO IMPLEMENT)

| Method | Endpoint | Description | Permission | Status |
|--------|----------|-------------|------------|--------|
| POST | `/files/upload/` | Upload document files | Data Entry | 🔄 Pending |
| GET | `/files/{file_id}/` | Get uploaded file | Authenticated | 🔄 Pending |
| DELETE | `/files/{file_id}/` | Delete uploaded file | Admin/Uploader | 🔄 Pending |
| POST | `/files/bulk-upload/` | Upload multiple files | Data Entry | 🔄 Pending |

---

## 13. Audit & Logs (🔄 TO IMPLEMENT)

| Method | Endpoint | Description | Permission | Status |
|--------|----------|-------------|------------|--------|
| GET | `/audit/logs/` | Get system audit logs | Admin | 🔄 Pending |
| GET | `/audit/user-activities/` | Get user activity logs | Admin | 🔄 Pending |
| GET | `/audit/data-changes/` | Get data change history | Admin | 🔄 Pending |
| GET | `/audit/login-history/` | Get login history | Admin | 🔄 Pending |

---

## Implementation Priority

### Phase 1 (High Priority)
1. ✅ **Users Management** - Already implemented
2. 🔄 **Suppliers Management** - Core business entity
3. 🔄 **Products Management** - Core business entity
4. 🔄 **Purchase Orders** - Core business process

### Phase 2 (Medium Priority)
5. 🔄 **Document Scanning APIs** - Core scanning functionality
6. 🔄 **Weight Bridge Operations** - Physical measurement process
7. 🔄 **Master Data & Dropdown APIs** - Support functionality

### Phase 3 (Lower Priority)
8. 🔄 **Quality Assurance & Deductions** - Business logic layer
9. 🔄 **Daily Reports & Comparisons** - Reporting functionality
10. 🔄 **Dashboard & Analytics** - Business intelligence
11. 🔄 **File Management** - Supporting infrastructure
12. 🔄 **Audit & Logs** - System monitoring

---

## Standard Response Formats

### Success Response
```json
{
  "success": true,
  "data": { ... },
  "message": "Operation completed successfully"
}
```

### Error Response
```json
{
  "success": false,
  "error": {
    "code": "ERROR_CODE",
    "message": "Error description",
    "details": { ... }
  }
}
```

### Pagination Response
```json
{
  "success": true,
  "data": {
    "results": [...],
    "count": 150,
    "next": "http://localhost:8000/api/v1/endpoint/?page=2",
    "previous": null,
    "page_size": 20,
    "total_pages": 8
  }
}
```

---

## Authentication

All endpoints (except login/refresh) require JWT token authentication:

```bash
Authorization: Bearer <access_token>
```

## Rate Limiting

- **General APIs**: 1000 requests per hour per user
- **File Upload**: 100 requests per hour per user
- **OCR/Scanning**: 500 requests per hour per user

## Notes

1. All timestamps are in ISO 8601 format with timezone
2. UUIDs are used for all primary keys
3. Soft delete is implemented where applicable
4. All money values are in decimal format with 2 decimal places
5. File uploads support common image formats (JPEG, PNG, PDF)
6. OCR processing is asynchronous for better performance
7. All user actions are logged for audit purposes