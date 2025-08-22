# Weight Bridge API Documentation

## New Endpoint: Get All Weight Bridge Entries with Deductions and PO Data

### Endpoint
```
GET /api/v1/weight-bridge/entries/all_with_deductions_and_po/
```

### Description
This endpoint retrieves all weight bridge entries with comprehensive deduction data and purchase order information including po_no, po_rate, status, and delivery_type.

### Query Parameters
- `vehicle_no` (optional): Filter by vehicle number (partial match)
- `supplier_id` (optional): Filter by supplier ID
- `po_no` (optional): Filter by purchase order number (partial match)
- `date_from` (optional): Filter entries from this date (YYYY-MM-DD format)
- `date_to` (optional): Filter entries up to this date (YYYY-MM-DD format)
- `truckout` (optional): Filter by truckout status ('true' or 'false')
- `qa_status` (optional): Filter by QA status ('true' or 'false')

### Response Format
The response includes pagination and contains an array of weight bridge entries with the following structure:

```json
{
  "count": 100,
  "next": "http://localhost:8000/api/v1/weight-bridge/entries/all_with_deductions_and_po/?page=2",
  "previous": null,
  "results": [
    {
      "weight_entry_id": "uuid",
      "vehicle_no": "MH12AB1234",
      "gross_weight": 5000.00,
      "tare_weight": 2000.00,
      "net_weight": 3000.00,
      "bill_weight": 2950.00,
      "bill_amount": 147500.00,
      "total_amt": 147500.00,
      "bag_quantity": 100,
      "rate": 500.00,
      "po_no": "PO-2024-0001",
      "bill_no": "BILL-001",
      "truckout": true,
      "qa_status": false,
      "entry_time": "2024-01-15T10:30:00Z",
      "created_at": "2024-01-15T10:30:00Z",
      "updated_at": "2024-01-15T11:45:00Z",
      "supplier": {
        "supplier_id": "uuid",
        "name": "Supplier Name",
        "license_no": "LIC123456",
        "gst_no": "GST123456789",
        "mandi_samiti_name": "Mandi Samiti"
      },
      "purchase_order": {
        "po_id": "uuid",
        "po_no": "PO-2024-0001",
        "po_date": "2024-01-10",
        "delivery_date": "2024-01-20",
        "status": "OPEN",
        "delivery_type": "PARTIAL",
        "total_quantity": 5000.00,
        "total_amount": 2500000.00,
        "supplier_name": "Supplier Name",
        "created_by": "broker_username",
        "order_items": [
          {
            "product_name": "Product Name",
            "quantity": 5000.00,
            "rate": 500.00,
            "total_value": 2500000.00
          }
        ]
      },
      "po_rate": 500.00,
      "deduction": {
        "deduction_id": "uuid",
        "op_inop": "op",
        "hecto_litre_weight": 75.50,
        "dalali_amount": 177.00,
        "variation": 0.00,
        "variation_deduction_amount": 0.00,
        "labour_amount": 177.00,
        "tds_amount": 162.25,
        "cd1_percentage_amount": 1475.00,
        "quality_deduction": 500.00,
        "bardana_deduction": 100.00,
        "bal_sauda": 25.00,
        "bill_extra": 0.00,
        "total_deduction_amount": 979.25,
        "created_at": "2024-01-15T12:00:00Z",
        "updated_at": "2024-01-15T12:00:00Z",
        "protein_deductions": [
          {
            "id": "uuid",
            "stack_no": 1,
            "protein_percentage": 12.50,
            "deduction_percentage": 2.00,
            "no_of_bags": 50,
            "deduction_amount": 300.00,
            "remark": "Stack 1 protein deduction",
            "created_at": "2024-01-15T12:00:00Z"
          }
        ],
        "moisture_deductions": [
          {
            "id": "uuid",
            "stack_no": 1,
            "moisture_percentage": 8.20,
            "deduction_percentage": 1.50,
            "no_of_bags": 50,
            "deduction_amount": 200.00,
            "remark": "Stack 1 moisture deduction",
            "created_at": "2024-01-15T12:00:00Z"
          }
        ],
        "bardana_deductions": [
          {
            "id": "uuid",
            "number_of_bags": 10,
            "bag_type": "jute",
            "quality": "good",
            "deduction_amount": 100.00,
            "remark": "Jute bags deduction",
            "created_at": "2024-01-15T12:00:00Z"
          }
        ],
        "extra_deductions": [
          {
            "id": "uuid",
            "remark": "Transportation charges",
            "deduction_percentage": 0.50,
            "no_of_bags": 0,
            "deduction_amount": 0.00,
            "created_at": "2024-01-15T12:00:00Z"
          }
        ]
      }
    }
  ]
}
```

### Key Features

1. **Complete Weight Bridge Data**: All weight bridge entry fields including weights, supplier info, and timestamps
2. **Purchase Order Information**: Full PO details including status, delivery_type, and order items
3. **PO Rate Calculation**: Automatically calculates the correct PO rate from order items
4. **Comprehensive Deduction Data**: All deduction types (protein, moisture, bardana, extra) with detailed information
5. **Filtering Options**: Multiple filter parameters for easy data retrieval
6. **Pagination**: Built-in pagination for large datasets

### Usage Examples

#### Get all entries
```
GET /api/v1/weight-bridge/entries/all_with_deductions_and_po/
```

#### Filter by vehicle number
```
GET /api/v1/weight-bridge/entries/all_with_deductions_and_po/?vehicle_no=MH12
```

#### Filter by date range
```
GET /api/v1/weight-bridge/entries/all_with_deductions_and_po/?date_from=2024-01-01&date_to=2024-01-31
```

#### Filter by PO number
```
GET /api/v1/weight-bridge/entries/all_with_deductions_and_po/?po_no=PO-2024
```

#### Filter by truckout status
```
GET /api/v1/weight-bridge/entries/all_with_deductions_and_po/?truckout=true
```

#### Combine multiple filters
```
GET /api/v1/weight-bridge/entries/all_with_deductions_and_po/?vehicle_no=MH12&truckout=true&qa_status=false
```

### Authentication
This endpoint requires authentication. Include the Authorization header with a valid JWT token:
```
Authorization: Bearer <your_jwt_token>
```

### Error Responses

#### 400 Bad Request
```json
{
  "error": "Invalid date_from format. Use YYYY-MM-DD"
}
```

#### 500 Internal Server Error
```json
{
  "error": "Error retrieving data: <error_message>"
}
```

### Performance Notes
- The endpoint uses optimized database queries with `select_related` and `prefetch_related`
- Purchase order data is fetched in bulk to minimize database hits
- Pagination is implemented to handle large datasets efficiently
- All decimal values are converted to float for JSON serialization
