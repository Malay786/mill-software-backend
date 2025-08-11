# Agra Rollers Backend Database Schema

## Overview

The Agra Rollers Backend uses a PostgreSQL database with Django ORM. The schema is designed for agricultural equipment and vehicle management, including user management, supplier management, product catalog, purchase orders, weight bridge operations, and OCR document processing.

## Database Configuration

### Development (SQLite)
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}
```

### Production (PostgreSQL)
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'agraroller_db',
        'USER': 'postgres',
        'PASSWORD': 'postgres',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

## Database Tables

### 1. Users Table (`users`)

**Purpose:** Stores user accounts and authentication information.

**Schema:**
```sql
CREATE TABLE users (
    user_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    password VARCHAR(128) NOT NULL,
    last_login TIMESTAMP WITH TIME ZONE,
    is_superuser BOOLEAN NOT NULL DEFAULT FALSE,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    phone VARCHAR(20),
    role VARCHAR(20) NOT NULL DEFAULT 'DATA_ENTRY',
    is_staff BOOLEAN NOT NULL DEFAULT FALSE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    date_joined TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
```

**Fields:**
- `user_id` (UUID, Primary Key): Unique identifier for the user
- `password` (VARCHAR(128)): Hashed password
- `last_login` (TIMESTAMP): Last login timestamp
- `is_superuser` (BOOLEAN): Superuser status
- `name` (VARCHAR(100)): Full name of the user
- `email` (VARCHAR(100), Unique): Email address (used for login)
- `phone` (VARCHAR(20)): Phone number with Indian format validation
- `role` (VARCHAR(20)): User role (ADMIN, WEIGHT_OPERATOR, DATA_ENTRY, ACCOUNTANT, SUPERVISOR, SUPPLIER)
- `is_staff` (BOOLEAN): Staff status
- `is_active` (BOOLEAN): Account active status
- `date_joined` (TIMESTAMP): Account creation date
- `created_at` (TIMESTAMP): Record creation timestamp
- `updated_at` (TIMESTAMP): Last update timestamp

**Indexes:**
- `users_email_idx` ON `email`
- `users_phone_idx` ON `phone`
- `users_created_at_idx` ON `created_at`
- `users_role_idx` ON `role`

**Constraints:**
- Email must be unique
- Phone number must match Indian format regex
- Role must be one of the predefined choices

### 2. Suppliers Table (`suppliers`)

**Purpose:** Stores supplier information for agricultural products.

**Schema:**
```sql
CREATE TABLE suppliers (
    supplier_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(150) UNIQUE NOT NULL,
    license_no VARCHAR(50) UNIQUE NOT NULL,
    gst_no VARCHAR(50),
    mandi_samiti_name VARCHAR(150),
    address TEXT,
    phone VARCHAR(20),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
```

**Fields:**
- `supplier_id` (UUID, Primary Key): Unique identifier for the supplier
- `name` (VARCHAR(150), Unique): Supplier company name
- `license_no` (VARCHAR(50), Unique): Supplier license number
- `gst_no` (VARCHAR(50)): GST registration number
- `mandi_samiti_name` (VARCHAR(150)): Mandi Samiti name
- `address` (TEXT): Complete address of the supplier
- `phone` (VARCHAR(20)): Contact phone number with Indian format validation
- `created_at` (TIMESTAMP): Record creation timestamp
- `updated_at` (TIMESTAMP): Last update timestamp

**Indexes:**
- `suppliers_name_idx` ON `name`
- `suppliers_license_no_idx` ON `license_no`

**Constraints:**
- Name must be unique
- License number must be unique
- Phone number must match Indian format regex

### 3. Products Table (`products`)

**Purpose:** Stores product catalog information.

**Schema:**
```sql
CREATE TABLE products (
    product_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) UNIQUE NOT NULL,
    hsn_code VARCHAR(50) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
```

**Fields:**
- `product_id` (UUID, Primary Key): Unique identifier for the product
- `name` (VARCHAR(100), Unique): Product name
- `hsn_code` (VARCHAR(50)): HSN (Harmonized System of Nomenclature) code
- `created_at` (TIMESTAMP): Record creation timestamp
- `updated_at` (TIMESTAMP): Last update timestamp

**Indexes:**
- `products_name_idx` ON `name`
- `products_hsn_code_idx` ON `hsn_code`

**Constraints:**
- Name must be unique

### 4. Purchase Orders Table (`purchase_orders`)

**Purpose:** Stores purchase order information.

**Schema:**
```sql
CREATE TABLE purchase_orders (
    po_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    po_no VARCHAR(50) UNIQUE NOT NULL,
    supplier_id UUID NOT NULL REFERENCES suppliers(supplier_id),
    created_by_id UUID NOT NULL REFERENCES users(user_id),
    po_date DATE NOT NULL,
    delivery_date DATE NOT NULL,
    status VARCHAR(10) NOT NULL DEFAULT 'OPEN',
    total_quantity DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    total_amount DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
```

**Fields:**
- `po_id` (UUID, Primary Key): Unique identifier for the purchase order
- `po_no` (VARCHAR(50), Unique): Purchase Order number
- `supplier_id` (UUID, Foreign Key): Reference to suppliers table
- `created_by_id` (UUID, Foreign Key): Reference to users table (who created the PO)
- `po_date` (DATE): Purchase order date
- `delivery_date` (DATE): Expected delivery date
- `status` (VARCHAR(10)): Order status (OPEN, PARTIAL, CLOSED)
- `total_quantity` (DECIMAL(10,2)): Total quantity ordered
- `total_amount` (DECIMAL(12,2)): Total order amount
- `created_at` (TIMESTAMP): Record creation timestamp
- `updated_at` (TIMESTAMP): Last update timestamp

**Indexes:**
- `purchase_orders_po_no_idx` ON `po_no`
- `purchase_orders_po_date_idx` ON `po_date`
- `purchase_orders_delivery_date_idx` ON `delivery_date`

**Constraints:**
- PO number must be unique
- Total quantity and amount must be >= 0
- Status must be one of the predefined choices

### 5. Order Items Table (`order_items`)

**Purpose:** Stores individual items within purchase orders.

**Schema:**
```sql
CREATE TABLE order_items (
    order_item_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    po_id UUID NOT NULL REFERENCES purchase_orders(po_id),
    product_id UUID NOT NULL REFERENCES products(product_id),
    quantity DECIMAL(10,2) NOT NULL,
    rate DECIMAL(10,2) NOT NULL,
    total_value DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    UNIQUE(po_id, product_id)
);
```

**Fields:**
- `order_item_id` (UUID, Primary Key): Unique identifier for the order item
- `po_id` (UUID, Foreign Key): Reference to purchase_orders table
- `product_id` (UUID, Foreign Key): Reference to products table
- `quantity` (DECIMAL(10,2)): Quantity ordered
- `rate` (DECIMAL(10,2)): Rate per unit
- `total_value` (DECIMAL(12,2)): Total value (quantity * rate)
- `created_at` (TIMESTAMP): Record creation timestamp
- `updated_at` (TIMESTAMP): Last update timestamp

**Constraints:**
- One product per purchase order (unique constraint on po_id, product_id)
- Quantity and rate must be > 0
- Total value is auto-calculated

### 6. Deductions Table (`deductions`)

**Purpose:** Stores deductions applied to purchase orders.

**Schema:**
```sql
CREATE TABLE deductions (
    deduction_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id UUID UNIQUE NOT NULL REFERENCES purchase_orders(po_id),
    protein_deduction DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    moisture_deduction DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    hectoliter_deduction DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    bardana_deduction DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    dalali DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    total_deductions DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
```

**Fields:**
- `deduction_id` (UUID, Primary Key): Unique identifier for the deduction
- `order_id` (UUID, Foreign Key, Unique): Reference to purchase_orders table
- `protein_deduction` (DECIMAL(10,2)): Protein-based deduction
- `moisture_deduction` (DECIMAL(10,2)): Moisture-based deduction
- `hectoliter_deduction` (DECIMAL(10,2)): Hectoliter weight deduction
- `bardana_deduction` (DECIMAL(10,2)): Bardana (packaging) deduction
- `dalali` (DECIMAL(10,2)): Dalali (commission) deduction
- `total_deductions` (DECIMAL(12,2)): Total of all deductions
- `created_at` (TIMESTAMP): Record creation timestamp
- `updated_at` (TIMESTAMP): Last update timestamp

**Constraints:**
- One deduction record per purchase order
- All deduction amounts must be >= 0
- Total deductions is auto-calculated

### 7. Weight Bridge Entries Table (`weight_bridge_entries`)

**Purpose:** Stores vehicle weight measurements at the weight bridge.

**Schema:**
```sql
CREATE TABLE weight_bridge_entries (
    weight_entry_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    vehicle_no VARCHAR(20) NOT NULL,
    gross_weight DECIMAL(10,2) NOT NULL,
    tare_weight DECIMAL(10,2) NOT NULL,
    net_weight DECIMAL(10,2) NOT NULL,
    supplier_id UUID NOT NULL REFERENCES suppliers(supplier_id),
    entry_time TIMESTAMP WITH TIME ZONE NOT NULL,
    total_amt DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    bag_quantity INTEGER NOT NULL DEFAULT 0,
    rate DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
```

**Fields:**
- `weight_entry_id` (UUID, Primary Key): Unique identifier for the weight entry
- `vehicle_no` (VARCHAR(20)): Vehicle registration number
- `gross_weight` (DECIMAL(10,2)): Gross weight of vehicle with load
- `tare_weight` (DECIMAL(10,2)): Tare weight of empty vehicle
- `net_weight` (DECIMAL(10,2)): Net weight of cargo (gross - tare)
- `supplier_id` (UUID, Foreign Key): Reference to suppliers table
- `entry_time` (TIMESTAMP): Time when weight entry was recorded
- `total_amt` (DECIMAL(10,2)): Total amount for this delivery
- `bag_quantity` (INTEGER): Number of bags
- `rate` (DECIMAL(10,2)): Rate per unit
- `created_at` (TIMESTAMP): Record creation timestamp
- `updated_at` (TIMESTAMP): Last update timestamp

**Indexes:**
- `weight_bridge_entries_vehicle_no_idx` ON `vehicle_no`
- `weight_bridge_entries_entry_time_idx` ON `entry_time`

**Constraints:**
- All weights must be >= 0
- Net weight is auto-calculated (gross - tare)
- Total amount, bag quantity, and rate must be >= 0

### 8. Deduction Configurations Table (`deduction_configs`)

**Purpose:** Stores configuration for weight bridge deductions.

**Schema:**
```sql
CREATE TABLE deduction_configs (
    config_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    bardana_type VARCHAR(10) NOT NULL,
    dalali_factor DECIMAL(5,2) NOT NULL DEFAULT 6.00,
    broker VARCHAR(1) NOT NULL,
    op_inop VARCHAR(4) NOT NULL,
    up_oup VARCHAR(4) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    UNIQUE(bardana_type, broker, op_inop, up_oup)
);
```

**Fields:**
- `config_id` (UUID, Primary Key): Unique identifier for the configuration
- `bardana_type` (VARCHAR(10)): Type of bardana (jute/plastic)
- `dalali_factor` (DECIMAL(5,2)): Dalali factor (default: 6.00)
- `broker` (VARCHAR(1)): Broker type (k/s/p/u/r/a/v)
- `op_inop` (VARCHAR(4)): OP/INOP status (op/inop)
- `up_oup` (VARCHAR(4)): UP/OUP status (up/oup)
- `is_active` (BOOLEAN): Whether this configuration is active
- `created_at` (TIMESTAMP): Record creation timestamp
- `updated_at` (TIMESTAMP): Last update timestamp

**Constraints:**
- Unique combination of bardana_type, broker, op_inop, up_oup
- Dalali factor must be >= 0

### 9. Weight Bridge Deductions Table (`weight_bridge_deductions`)

**Purpose:** Stores deduction details for weight bridge entries.

**Schema:**
```sql
CREATE TABLE weight_bridge_deductions (
    deduction_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    weight_entry_id UUID UNIQUE NOT NULL REFERENCES weight_bridge_entries(weight_entry_id),
    protein_content DECIMAL(5,2),
    moisture_content DECIMAL(5,2),
    moisture_deduction_percentage DECIMAL(5,2) NOT NULL DEFAULT 0.00,
    moisture_deduction_amount DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    hecto_litre_weight DECIMAL(6,2),
    jute_bags_count INTEGER NOT NULL DEFAULT 0,
    plastic_bags_count INTEGER NOT NULL DEFAULT 0,
    total_bags INTEGER NOT NULL DEFAULT 0,
    bardana_deduction_amount DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    broker VARCHAR(1) NOT NULL,
    op_inop VARCHAR(4) NOT NULL,
    up_oup VARCHAR(4) NOT NULL,
    dalali_amount DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    labour_amount DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    tds_amount DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    cd1_percentage_amount DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    total_deduction_amount DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    final_amount DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    moisture_remark TEXT,
    bardana_remark TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
```

**Fields:**
- `deduction_id` (UUID, Primary Key): Unique identifier for the deduction
- `weight_entry_id` (UUID, Foreign Key, Unique): Reference to weight_bridge_entries table
- `protein_content` (DECIMAL(5,2)): Protein content percentage
- `moisture_content` (DECIMAL(5,2)): Moisture content percentage
- `moisture_deduction_percentage` (DECIMAL(5,2)): Deduction percentage applied for moisture
- `moisture_deduction_amount` (DECIMAL(10,2)): Total moisture deduction amount
- `hecto_litre_weight` (DECIMAL(6,2)): Hecto litre weight (deci)
- `jute_bags_count` (INTEGER): Number of jute bags
- `plastic_bags_count` (INTEGER): Number of plastic bags
- `total_bags` (INTEGER): Total number of bags (auto-calculated)
- `bardana_deduction_amount` (DECIMAL(10,2)): Total bardana deduction amount
- `broker` (VARCHAR(1)): Broker type (k/s/p/u/r/a/v)
- `op_inop` (VARCHAR(4)): OP/INOP status (op/inop)
- `up_oup` (VARCHAR(4)): UP/OUP status (up/oup)
- `dalali_amount` (DECIMAL(10,2)): Dalali amount
- `labour_amount` (DECIMAL(10,2)): Labour amount
- `tds_amount` (DECIMAL(10,2)): TDS amount
- `cd1_percentage_amount` (DECIMAL(10,2)): CD1% amount
- `total_deduction_amount` (DECIMAL(10,2)): Total deduction amount (excluding TDS and CD1%)
- `final_amount` (DECIMAL(10,2)): Final amount after all deductions
- `moisture_remark` (TEXT): Operator remarks for moisture deductions
- `bardana_remark` (TEXT): Operator remarks for bardana deductions
- `created_at` (TIMESTAMP): Record creation timestamp
- `updated_at` (TIMESTAMP): Last update timestamp

**Constraints:**
- One deduction record per weight bridge entry
- All amounts must be >= 0
- Bag counts must be >= 0
- Total bags is auto-calculated (jute + plastic)

### 10. OCR Sessions Table (`ocr_sessions`)

**Purpose:** Tracks OCR processing sessions for audit purposes.

**Schema:**
```sql
CREATE TABLE ocr_sessions (
    session_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    vehicle_number VARCHAR(20),
    uploaded_by_id UUID NOT NULL REFERENCES users(user_id),
    status VARCHAR(30) NOT NULL DEFAULT 'UPLOADED',
    documents_uploaded JSONB NOT NULL DEFAULT '[]',
    documents_processed JSONB NOT NULL DEFAULT '[]',
    is_validated BOOLEAN NOT NULL DEFAULT FALSE,
    validated_by_id UUID REFERENCES users(user_id),
    validated_at TIMESTAMP WITH TIME ZONE,
    weight_bridge_entry_created BOOLEAN NOT NULL DEFAULT FALSE,
    weight_bridge_entry_id UUID,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
```

**Fields:**
- `session_id` (UUID, Primary Key): Unique identifier for the OCR session
- `vehicle_number` (VARCHAR(20)): Vehicle number extracted from documents
- `uploaded_by_id` (UUID, Foreign Key): Reference to users table
- `status` (VARCHAR(30)): Processing status (UPLOADED, PROCESSING, COMPLETED, FAILED, VALIDATED, READY_FOR_WEIGHT_BRIDGE)
- `documents_uploaded` (JSONB): List of uploaded document types
- `documents_processed` (JSONB): List of processed document types
- `is_validated` (BOOLEAN): Whether the session has been validated
- `validated_by_id` (UUID, Foreign Key): Reference to users table (who validated)
- `validated_at` (TIMESTAMP): Validation timestamp
- `weight_bridge_entry_created` (BOOLEAN): Whether weight bridge entry was created
- `weight_bridge_entry_id` (UUID): Reference to weight bridge entry if created
- `created_at` (TIMESTAMP): Record creation timestamp
- `updated_at` (TIMESTAMP): Last update timestamp

**Indexes:**
- `ocr_sessions_vehicle_number_idx` ON `vehicle_number`

### 11. OCR Processing Logs Table (`ocr_processing_logs`)

**Purpose:** Logs OCR processing activities for audit and debugging.

**Schema:**
```sql
CREATE TABLE ocr_processing_logs (
    log_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL,
    activity_type VARCHAR(50) NOT NULL,
    document_type VARCHAR(20),
    status VARCHAR(30) NOT NULL,
    success BOOLEAN NOT NULL DEFAULT TRUE,
    error_message TEXT,
    processing_time_ms INTEGER,
    confidence_score DECIMAL(3,2),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
```

**Fields:**
- `log_id` (UUID, Primary Key): Unique identifier for the log entry
- `session_id` (UUID): Reference to OCR session
- `activity_type` (VARCHAR(50)): Type of activity (document_upload, ocr_processing, validation, weight_bridge_entry)
- `document_type` (VARCHAR(20)): Type of document processed
- `status` (VARCHAR(30)): Processing status
- `success` (BOOLEAN): Whether the activity was successful
- `error_message` (TEXT): Error message if failed
- `processing_time_ms` (INTEGER): Processing time in milliseconds
- `confidence_score` (DECIMAL(3,2)): OCR confidence score
- `created_at` (TIMESTAMP): Record creation timestamp

**Indexes:**
- `ocr_processing_logs_session_id_idx` ON `session_id`

## Relationships

### Foreign Key Relationships

1. **Purchase Orders → Suppliers**
   - `purchase_orders.supplier_id` → `suppliers.supplier_id`

2. **Purchase Orders → Users**
   - `purchase_orders.created_by_id` → `users.user_id`

3. **Order Items → Purchase Orders**
   - `order_items.po_id` → `purchase_orders.po_id`

4. **Order Items → Products**
   - `order_items.product_id` → `products.product_id`

5. **Deductions → Purchase Orders**
   - `deductions.order_id` → `purchase_orders.po_id`

6. **Weight Bridge Entries → Suppliers**
   - `weight_bridge_entries.supplier_id` → `suppliers.supplier_id`

7. **Weight Bridge Deductions → Weight Bridge Entries**
   - `weight_bridge_deductions.weight_entry_id` → `weight_bridge_entries.weight_entry_id`

8. **OCR Sessions → Users (Uploaded By)**
   - `ocr_sessions.uploaded_by_id` → `users.user_id`

9. **OCR Sessions → Users (Validated By)**
   - `ocr_sessions.validated_by_id` → `users.user_id`

### One-to-One Relationships

1. **Purchase Order ↔ Deduction**
   - One purchase order has exactly one deduction record

2. **Weight Bridge Entry ↔ Weight Bridge Deduction**
   - One weight bridge entry has exactly one deduction record

### One-to-Many Relationships

1. **Supplier → Purchase Orders**
   - One supplier can have multiple purchase orders

2. **Supplier → Weight Bridge Entries**
   - One supplier can have multiple weight bridge entries

3. **User → Purchase Orders (Created By)**
   - One user can create multiple purchase orders

4. **User → OCR Sessions (Uploaded By)**
   - One user can upload multiple OCR sessions

5. **Purchase Order → Order Items**
   - One purchase order can have multiple order items

6. **Product → Order Items**
   - One product can be in multiple order items

7. **OCR Session → OCR Processing Logs**
   - One OCR session can have multiple processing logs

## Data Types and Constraints

### UUID Fields
- All primary keys use UUID type for better distribution and security
- Generated using `gen_random_uuid()` function

### Decimal Fields
- Used for monetary amounts and weights
- Precision and scale specified for each field
- Minimum value constraints (>= 0) where applicable

### Text Fields
- `VARCHAR` for fixed-length strings with validation
- `TEXT` for variable-length content
- `JSONB` for structured data storage

### Timestamp Fields
- `TIMESTAMP WITH TIME ZONE` for all datetime fields
- Auto-generated `created_at` and `updated_at` fields
- Timezone-aware using Asia/Kolkata

### Boolean Fields
- Used for status flags and active/inactive states
- Default values specified where appropriate

## Indexes

### Primary Indexes
- All tables have UUID primary key indexes

### Foreign Key Indexes
- Automatically created for all foreign key relationships

### Custom Indexes
- Email and phone indexes for users table
- Name and license number indexes for suppliers table
- Name and HSN code indexes for products table
- PO number and date indexes for purchase orders table
- Vehicle number and entry time indexes for weight bridge entries
- Vehicle number index for OCR sessions

## Constraints

### Unique Constraints
- Email addresses must be unique across users
- Phone numbers must be unique across users
- Supplier names must be unique
- Supplier license numbers must be unique
- Product names must be unique
- Purchase order numbers must be unique
- One product per purchase order
- One deduction per purchase order
- One weight bridge entry per deduction

### Check Constraints
- All monetary amounts must be >= 0
- All weights must be >= 0
- All quantities must be >= 0
- All bag counts must be >= 0
- Phone numbers must match Indian format regex
- Email addresses must be valid format

### Not Null Constraints
- Critical fields marked as NOT NULL
- Default values provided where appropriate

## Data Validation

### Application-Level Validation
- Django model validators for field-level validation
- Custom validators for business logic
- Serializer validation for API requests

### Database-Level Validation
- Check constraints for data integrity
- Foreign key constraints for referential integrity
- Unique constraints for data uniqueness

## Backup and Recovery

### Backup Strategy
- Daily automated backups of PostgreSQL database
- Point-in-time recovery capability
- Backup retention for 30 days

### Recovery Procedures
- Full database restore from backup
- Selective table restore
- Data migration scripts for schema changes

## Performance Considerations

### Query Optimization
- Proper indexing on frequently queried fields
- Composite indexes for complex queries
- Query optimization using Django ORM

### Database Maintenance
- Regular VACUUM operations
- Statistics updates
- Index maintenance

## Security

### Data Protection
- Encrypted connections to database
- Role-based access control
- Audit logging for sensitive operations

### Access Control
- Database user permissions
- Application-level authentication
- API-level authorization
