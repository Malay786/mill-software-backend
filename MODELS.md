# Weight Bridge Models Documentation

## Overview

The Weight Bridge module manages vehicle weight measurements, deductions, and related business logic for agricultural commodity processing. This document provides detailed information about all models, their relationships, and usage patterns.

---

## Table of Contents

1. [WeightBridgeEntry](#weightbridgeentry)
2. [PartialOrder](#partialorder)
3. [DeductionConfig](#deductionconfig)
4. [WeightBridgeDeduction](#weightbridgededuction)
5. [ProteinDeduction](#proteindeduction)
6. [MoistureDeduction](#moisturededuction)
7. [BardanaDeduction](#bardanadeduction)
8. [ExtraDeduction](#extradeduction)
9. [Model Relationships](#model-relationships)
10. [Database Schema](#database-schema)
11. [Usage Examples](#usage-examples)

---

## WeightBridgeEntry

**Table**: `weight_bridge_entries`  
**Description**: Core model representing vehicle weight measurements at the weight bridge.

### Fields

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `weight_entry_id` | UUID | Primary Key, Auto-generated | Unique identifier for the weight entry |
| `vehicle_no` | CharField(20) | Indexed | Vehicle registration number |
| `gross_weight` | DecimalField(10,2) | Min: 0.00 | Gross weight of vehicle with load |
| `tare_weight` | DecimalField(10,2) | Min: 0.00, Default: 0.00 | Tare weight of empty vehicle |
| `net_weight` | DecimalField(10,2) | Min: 0.00, Auto-calculated | Net weight of cargo (gross - tare - bag_weight) |
| `bill_weight` | DecimalField(10,2) | Min: 0.00, Default: 0.00 | Bill weight used for invoicing |
| `supplier` | ForeignKey | Required | Associated supplier |
| `entry_time` | DateTimeField | Indexed | Time when weight entry was recorded |
| `total_amt` | DecimalField(10,2) | Min: 0.00, Auto-calculated | Total amount for this delivery (po_rate * bill_weight) |
| `bag_quantity` | IntegerField | Min: 0, Default: 0 | Number of bags |
| `rate` | DecimalField(10,2) | Min: 0.00, Default: 0.00 | Rate per unit (fallback if PO not available) |
| `po_no` | CharField(50) | Optional, Indexed | Purchase Order number |
| `bill_no` | CharField(50) | Optional, Indexed | Bill/Invoice number |
| `bill_amount` | Removed |  | Removed from model |
| `truckout` | BooleanField | Default: False | Whether truck has left premises |
| `qa_status` | BooleanField | Default: False | Whether this entry has passed QA |
| `created_at` | DateTimeField | Auto-created | Entry creation timestamp |
| `updated_at` | DateTimeField | Auto-updated | Last update timestamp |

### Relationships
- **One-to-One**: `WeightBridgeDeduction` (via `deduction` reverse relationship)
- **One-to-One**: `PartialOrder` (via `partial_order_record` reverse relationship)
- **Many-to-One**: `Supplier` (via `supplier` field)

### Methods

#### `save()`
- Automatically calculates `net_weight` and `total_amt`
- Formula: `net_weight = gross_weight - tare_weight - (bag_quantity * 0.665)`
- Formula: `total_amt = po_rate * bill_weight`

#### `get_po_rate()`
- Gets the rate from the associated purchase order
- Falls back to the `rate` field if PO is not available
- Returns the rate per quintal for calculations

#### `__str__()`
- Returns: `"Vehicle {vehicle_no} - {supplier.name} ({entry_time})"`

### Usage Example

```python
# Create a new weight bridge entry
entry = WeightBridgeEntry.objects.create(
    vehicle_no="MH12AB1234",
    gross_weight=Decimal("5000.00"),
    supplier=supplier,
    entry_time=timezone.now(),
    bag_quantity=100,
    rate=Decimal("500.00"),  # Fallback rate
    po_no="PO-2024-0001",
    bill_weight=Decimal("4500.00")
)

# Auto-calculated values:
# net_weight = 5000.00 - 2000.00 - (100 * 0.665) = 5000.00 - 2000.00 - 66.5 = 2933.50
# total_amt = po_rate * 4500.00 (if PO rate is 500, then 500 * 4500 = 2250000.00)

# When truck leaves, set truckout status
entry.truckout = True
entry.save()  # This will auto-calculate net_weight and total_amt
```

---

## PartialOrder

**Table**: `partial_orders`  
**Description**: Records partial deliveries against purchase orders.

### Fields

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | UUID | Primary Key, Auto-generated | Unique identifier |
| `po_no` | CharField(50) | Indexed | Purchase Order number |
| `weight_entry` | OneToOneField | Required | Associated weight bridge entry |
| `order_weight` | DecimalField(10,2) | Min: 0.00 | Bill weight of this partial delivery |
| `created_at` | DateTimeField | Auto-created | Creation timestamp |
| `updated_at` | DateTimeField | Auto-updated | Last update timestamp |

### Relationships
- **One-to-One**: `WeightBridgeEntry` (via `weight_entry` field)

### Usage Example

```python
# Create partial order when delivery is partial
partial_order = PartialOrder.objects.create(
    po_no="PO-2024-0001",
    weight_entry=weight_entry,
    order_weight=Decimal("800.00")
)
```

---

## DeductionConfig

**Table**: `deduction_configs`  
**Description**: Configuration for deduction calculations including bardana, dalali, and other factors.

### Fields

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `config_id` | UUID | Primary Key, Auto-generated | Unique identifier |
| `bardana_type` | CharField(10) | Choices: jute/plastic | Type of bardana |
| `dalali_factor` | DecimalField(5,2) | Min: 0.00, Default: 6.00 | Dalali factor |
| `broker` | CharField(1) | Choices: k/s/p/u/r/a/v | Broker type |
| `op_inop` | CharField(4) | Choices: op/inop | OP/INOP status |
| `up_oup` | CharField(4) | Choices: up/oup | UP/OUP status |
| `is_active` | BooleanField | Default: True | Whether config is active |
| `created_at` | DateTimeField | Auto-created | Creation timestamp |
| `updated_at` | DateTimeField | Auto-updated | Last update timestamp |

### Choices

#### Bardana Types
- `jute` - Jute bags
- `plastic` - Plastic bags

#### Broker Types
- `k` - Broker K
- `s` - Broker S
- `p` - Broker P
- `u` - Broker U
- `r` - Broker R
- `a` - Broker A
- `v` - Broker V

#### OP/INOP Status
- `op` - OP (Operational)
- `inop` - INOP (Inoperational)

#### UP/OUP Status
- `up` - UP
- `oup` - OUP

### Constraints
- **Unique Together**: `['bardana_type', 'broker', 'op_inop', 'up_oup']`

### Usage Example

```python
# Create deduction configuration
config = DeductionConfig.objects.create(
    bardana_type='jute',
    dalali_factor=Decimal('6.00'),
    broker='k',
    op_inop='op',
    up_oup='up',
    is_active=True
)
```

---

## WeightBridgeDeduction

**Table**: `weight_bridge_deductions`  
**Description**: Main deduction table serving as central reference for all deduction types. Contains auto-calculated fields and links to specific deduction type tables.

### Fields

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `deduction_id` | UUIDField | Primary Key, Auto-generated | Unique identifier |
| `weight_entry` | OneToOneField | Required | Associated weight bridge entry |
| `op_inop` | CharField(4) | Choices: op/inop | OP/INOP status (admin only) |
| `quality_deduction` | DecimalField(10,2) | Min: 0.00, Default: 0.00 | Quality deduction amount (auto-calculated: sum of all protein + moisture + extra deduction amounts) |
| `bardana_deduction` | DecimalField(10,2) | Min: 0.00, Default: 0.00 | Bardana deduction amount |
| `bal_sauda` | DecimalField(10,2) | Min: 0.00, Default: 0.00 | Bal sauda amount |
| `bill_extra` | DecimalField(10,2) | Min: 0.00, Default: 0.00 | Bill extra amount (auto-calculated: bill_amount - total_amt if > 50, else 0) |
| `hecto_litre_weight` | DecimalField(6,2) | Optional, Min: 0.00 | Hectolitre weight (optional) |
| `dalali_amount` | DecimalField(10,2) | Min: 0.00, Default: 0.00 | Dalali/commission amount (auto-calculated: dalali_factor * bill_weight) |
| `variation` | DecimalField(10,2) | Min: 0.00, Default: 0.00 | Variation value (weight/amount variation) |
| `variation_deduction_amount` | DecimalField(10,2) | Min: 0.00, Default: 0.00 | Deduction amount due to variation |
| `labour_amount` | DecimalField(10,2) | Min: 0.00, Default: 0.00 | Labour/handling charge (auto-calculated: dalali_factor * bill_weight) |
| `tds_amount` | DecimalField(10,2) | Min: 0.00, Default: 0.00 | TDS amount (auto-calculated: INOP=bill_amount*5%, OP=bill_amount*0.11%, rounded to 2 decimals) |
| `cd1_percentage_amount` | DecimalField(10,2) | Min: 0.00, Default: 0.00 | CD1% amount (auto-calculated: bill_amount * broker_cd1_percentage / 100, NOT included in total deduction) |
| `total_deduction_amount` | DecimalField(10,2) | Min: 0.00, Default: 0.00 | Total deduction amount (auto-calculated) |
| `created_at` | DateTimeField | Auto-created | Creation timestamp |
| `updated_at` | DateTimeField | Auto-updated | Last update timestamp |

### Relationships
- **One-to-One**: `WeightBridgeEntry` (via `weight_entry` field)
- **One-to-Many**: `ProteinDeduction` (via `protein_deductions` reverse relationship)
- **One-to-Many**: `MoistureDeduction` (via `moisture_deductions` reverse relationship)
- **One-to-Many**: `BardanaDeduction` (via `bardana_deductions` reverse relationship)
- **One-to-Many**: `ExtraDeduction` (via `extra_deductions` reverse relationship)

### Methods

#### `calculate_total_deduction()`
Calculates total deduction amount from all related deduction types:

**Formula**: `quality_deduction + bardana_deduction + dalali_amount + bal_sauda + bill_extra + variation_deduction_amount + labour_amount`

**Note**: CD1 percentage amount is NOT included in total deduction.

#### `calculate_quality_deduction()`
Calculates quality deduction by summing all protein, moisture, and extra deduction amounts:

**Formula**: `sum(protein_deductions.deduction_amount) + sum(moisture_deductions.deduction_amount) + sum(extra_deductions.deduction_amount)`

#### `calculate_bill_extra()`
Auto-calculates bill extra amount:

**Formula**: `bill_amount - total_amt` (if > 50, else 0)

#### `calculate_cd1_amount()`
Calculates CD1 percentage amount based on broker's CD1 percentage:

**Formula**: `bill_amount * (broker_cd1_percentage / 100)`

**Process**:
1. Get broker from purchase order (`po_no` → `PurchaseOrder.created_by` → `Broker`)
2. Get broker's CD1 percentage
3. Calculate: `bill_amount * (cd1_percentage / 100)`

#### `calculate_tds_amount()`
Calculates TDS amount based on OP/INOP status:

**Formula**: 
- **INOP**: `bill_amount * 5%` (rounded to 2 decimals)
- **OP**: `bill_amount * 0.11%` (rounded to 2 decimals)

#### `get_broker_from_po()`
Gets broker from purchase order created by:

**Process**:
1. Get `po_no` from weight entry
2. Find purchase order by `po_no`
3. Get user who created the PO
4. Verify user role is 'BROKER'
5. Return broker profile

#### `save()`
Override save method to auto-calculate all amounts:

**Auto-calculations**:
1. Quality deduction (sum of protein + moisture + extra)
2. CD1 amount (based on broker's percentage)
3. TDS amount (based on OP/INOP status)
4. Total deduction amount

### Usage Example

```python
from decimal import Decimal
from apps.weight_bridge.models import WeightBridgeDeduction

# Create main deduction (auto-calculations happen on save)
deduction = WeightBridgeDeduction.objects.create(
    weight_entry=weight_entry,
    op_inop='op',
    bardana_deduction=Decimal('100.00'),
    bal_sauda=Decimal('25.00')
)

# All amounts are auto-calculated on save:
# - quality_deduction: sum of protein + moisture + extra deductions
# - cd1_percentage_amount: bill_amount * broker_cd1_percentage / 100
# - tds_amount: bill_amount * (5% for INOP, 0.11% for OP)
# - bill_extra: bill_amount - total_amt (if > 50, else 0)
# - dalali_amount: dalali_factor * bill_weight
# - labour_amount: dalali_factor * bill_weight
# - total_deduction_amount: sum of all deduction components

print(f"Quality Deduction: ₹{deduction.quality_deduction}")
print(f"CD1 Amount: ₹{deduction.cd1_percentage_amount}")
print(f"TDS Amount: ₹{deduction.tds_amount}")
print(f"Total Deduction: ₹{deduction.total_deduction_amount}")
```

---

## ProteinDeduction

**Table**: `protein_deductions`  
**Description**: Protein deduction details with support for multiple stacks.

### Fields

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | UUIDField | Primary Key, Auto-generated | Unique identifier |
| `deduction` | ForeignKey | Required | Associated main deduction |
| `stack_no` | IntegerField | Min: 1 | Stack number (1, 2, 3, etc.) |
| `protein_percentage` | DecimalField(5,2) | Min: 0.00 | Protein percentage for this stack |
| `remark` | TextField | Optional | Remarks for this protein deduction |
| `deduction_percentage` | DecimalField(5,2) | Min: 0.00, Default: 0.00 | Deduction percentage |
| `no_of_bags` | IntegerField | Min: 0, Default: 0 | Number of bags for this protein stack (admin only) |
| `deduction_amount` | DecimalField(10,2) | Min: 0.00, Default: 0.00 | Deduction amount for this protein stack (auto-calculated) |
| `created_at` | DateTimeField | Auto-created | Creation timestamp |
| `updated_at` | DateTimeField | Auto-updated | Last update timestamp |

### Methods

#### `calculate_deduction_amount()`
Auto-calculates deduction amount for this protein stack:

**Formula**: `no_of_bags * 60 * po_rate * (deduction_percentage / 100)`

**Process**:
1. Get PO rate from associated weight entry
2. Calculate: `no_of_bags * 60kg * po_rate * (deduction_percentage / 100)`
3. Convert to quintals: `(no_of_bags * 60) / 100 * po_rate * (deduction_percentage / 100)`

### Relationships
- **Many-to-One**: `WeightBridgeDeduction` (via `deduction` field)

### Usage Example

```python
from decimal import Decimal
from apps.weight_bridge.models import ProteinDeduction

# Create protein deduction (auto-calculates deduction_amount on save)
protein_deduction = ProteinDeduction.objects.create(
    deduction=deduction,
    stack_no=1,
    protein_percentage=Decimal('12.50'),
    deduction_percentage=Decimal('2.00'),
    no_of_bags=50,
    remark='Stack 1 protein deduction'
)

# Deduction amount is auto-calculated: 50 * 60 * po_rate * (2.00 / 100)
print(f"Protein Deduction Amount: ₹{protein_deduction.deduction_amount}")
```

---

## MoistureDeduction

**Table**: `moisture_deductions`  
**Description**: Moisture deduction details with support for multiple stacks.

### Fields

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | UUID | Primary Key, Auto-generated | Unique identifier |
| `deduction` | ForeignKey | Required | Associated main deduction |
| `stack_no` | IntegerField | Min: 1 | Stack number (1, 2, 3, etc.) |
| `moisture_percentage` | DecimalField(5,2) | Min: 0.00 | Moisture percentage for this stack |
| `remark` | TextField | Optional | Remarks for this moisture deduction |
| `deduction_percentage` | DecimalField(5,2) | Min: 0.00, Default: 0.00 | Deduction percentage |
| `created_at` | DateTimeField | Auto-created | Creation timestamp |
| `updated_at` | DateTimeField | Auto-updated | Last update timestamp |

### Relationships
- **Many-to-One**: `WeightBridgeDeduction` (via `deduction` field)

### Usage Example

```python
# Create moisture deduction
moisture_deduction = MoistureDeduction.objects.create(
    deduction=deduction,
    stack_no=1,
    moisture_percentage=Decimal('8.20'),
    deduction_percentage=Decimal('1.50'),
    remark='Stack 1 moisture deduction'
)
```

---

## BardanaDeduction

**Table**: `bardana_deductions`  
**Description**: Bardana (bag) deduction details.

### Fields

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | UUID | Primary Key, Auto-generated | Unique identifier |
| `deduction` | ForeignKey | Required | Associated main deduction |
| `number_of_bags` | IntegerField | Min: 0 | Number of bags |
| `bag_type` | CharField(20) | Choices: jute/plastic/other | Type of bag |
| `quality` | CharField(20) | Choices: good/average/poor/damaged | Quality of bags |
| `remark` | TextField | Optional | Remarks for this bardana deduction |
| `deduction_amount` | DecimalField(10,2) | Min: 0.00, Default: 0.00 | Deduction amount |
| `created_at` | DateTimeField | Auto-created | Creation timestamp |
| `updated_at` | DateTimeField | Auto-updated | Last update timestamp |

### Choices

#### Bag Types
- `jute` - Jute bags
- `plastic` - Plastic bags
- `other` - Other types

#### Quality Choices
- `good` - Good quality
- `average` - Average quality
- `poor` - Poor quality
- `damaged` - Damaged bags

### Relationships
- **Many-to-One**: `WeightBridgeDeduction` (via `deduction` field)

### Usage Example

```python
# Create bardana deduction
bardana_deduction = BardanaDeduction.objects.create(
    deduction=deduction,
    number_of_bags=10,
    bag_type='jute',
    quality='good',
    deduction_amount=Decimal('100.00'),
    remark='Jute bags deduction'
)
```

---

## ExtraDeduction

**Table**: `extra_deductions`  
**Description**: Extra deduction details for miscellaneous deductions.

### Fields

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | UUID | Primary Key, Auto-generated | Unique identifier |
| `deduction` | ForeignKey | Required | Associated main deduction |
| `remark` | TextField | Required | Reason/description for deduction |
| `deduction_percentage` | DecimalField(5,2) | Min: 0.00 | Deduction percentage |
| `created_at` | DateTimeField | Auto-created | Creation timestamp |
| `updated_at` | DateTimeField | Auto-updated | Last update timestamp |

### Relationships
- **Many-to-One**: `WeightBridgeDeduction` (via `deduction` field)

### Usage Example

```python
# Create extra deduction
extra_deduction = ExtraDeduction.objects.create(
    deduction=deduction,
    remark='Transportation charges',
    deduction_percentage=Decimal('0.50')
)
```

---

## Model Relationships

### Entity Relationship Diagram

```
WeightBridgeEntry (1) ←→ (1) WeightBridgeDeduction (1) ←→ (M) ProteinDeduction
                                    ↓
                              (M) MoistureDeduction
                                    ↓
                              (M) BardanaDeduction
                                    ↓
                              (M) ExtraDeduction

WeightBridgeEntry (1) ←→ (1) PartialOrder

Supplier (1) ←→ (M) WeightBridgeEntry

DeductionConfig (Independent configuration table)
```

### Relationship Details

1. **WeightBridgeEntry ↔ WeightBridgeDeduction**: One-to-One
   - Each weight entry can have one deduction record
   - Each deduction belongs to one weight entry

2. **WeightBridgeEntry ↔ PartialOrder**: One-to-One
   - Each weight entry can have one partial order record
   - Each partial order belongs to one weight entry

3. **WeightBridgeDeduction ↔ Deduction Types**: One-to-Many
   - One deduction can have multiple protein deductions
   - One deduction can have multiple moisture deductions
   - One deduction can have multiple bardana deductions
   - One deduction can have multiple extra deductions

4. **Supplier ↔ WeightBridgeEntry**: One-to-Many
   - One supplier can have multiple weight entries
   - Each weight entry belongs to one supplier

---

## Database Schema

### Table Names
- `weight_bridge_entries` - Main weight bridge entries
- `partial_orders` - Partial order records
- `deduction_configs` - Deduction configurations
- `weight_bridge_deductions` - Main deduction records
- `protein_deductions` - Protein deduction details
- `moisture_deductions` - Moisture deduction details
- `bardana_deductions` - Bardana deduction details
- `extra_deductions` - Extra deduction details

### Indexes
- `weight_bridge_entries`: `vehicle_no`, `entry_time`
- `partial_orders`: `po_no`
- `deduction_configs`: Unique constraint on `['bardana_type', 'broker', 'op_inop', 'up_oup']`

### Foreign Key Constraints
- All foreign keys use CASCADE delete
- UUID fields for primary keys ensure uniqueness across distributed systems

---

## Usage Examples

### Complete Workflow Example

```python
from decimal import Decimal
from django.utils import timezone
from apps.weight_bridge.models import *

# 1. Create weight bridge entry
entry = WeightBridgeEntry.objects.create(
    vehicle_no="MH12AB1234",
    gross_weight=Decimal("5000.00"),
    supplier=supplier,
    entry_time=timezone.now(),
    total_amt=Decimal("50000.00"),
    bag_quantity=100,
    rate=Decimal("500.00"),
    po_no="PO-2024-0001"
)

# 2. When truck leaves, set tare weight
entry.tare_weight = Decimal("2000.00")
entry.truckout = True
entry.save()  # Auto-calculates net_weight = 3000.00

# 3. Create main deduction
deduction = WeightBridgeDeduction.objects.create(
    weight_entry=entry,
    op_inop='op',
    tds_amount=Decimal('50.00'),
    cd1_percentage_amount=Decimal('25.00')
)

# 4. Add protein deductions
ProteinDeduction.objects.create(
    deduction=deduction,
    stack_no=1,
    protein_percentage=Decimal('12.50'),
    deduction_percentage=Decimal('2.00'),
    remark='Stack 1 protein'
)

# 5. Add moisture deductions
MoistureDeduction.objects.create(
    deduction=deduction,
    stack_no=1,
    moisture_percentage=Decimal('8.20'),
    deduction_percentage=Decimal('1.50'),
    remark='Stack 1 moisture'
)

# 6. Add bardana deductions
BardanaDeduction.objects.create(
    deduction=deduction,
    number_of_bags=10,
    bag_type='jute',
    quality='good',
    deduction_amount=Decimal('100.00'),
    remark='Jute bags'
)

# 7. Add extra deductions
ExtraDeduction.objects.create(
    deduction=deduction,
    remark='Transportation charges',
    deduction_percentage=Decimal('0.50')
)

# 8. Calculate total deductions
total = deduction.calculate_total_deduction()
deduction.save()

print(f"Total deduction: ₹{total}")
print(f"Final amount: ₹{deduction.final_amount}")
```

### Query Examples

```python
# Get all entries for a specific vehicle
entries = WeightBridgeEntry.objects.filter(vehicle_no="MH12AB1234")

# Get all deductions with related data
deductions = WeightBridgeDeduction.objects.select_related('weight_entry__supplier').prefetch_related(
    'protein_deductions', 'moisture_deductions', 'bardana_deductions', 'extra_deductions'
)

# Get entries without deductions
entries_without_deductions = WeightBridgeEntry.objects.filter(deduction__isnull=True)

# Get partial orders for a specific PO
partial_orders = PartialOrder.objects.filter(po_no="PO-2024-0001")

# Get active deduction configurations
active_configs = DeductionConfig.objects.filter(is_active=True)
```

---

## Business Logic

### Weight Calculations
1. **Net Weight**: Automatically calculated as `gross_weight - tare_weight`
2. **Bill Weight**: Can be set independently for invoicing purposes
3. **Deduction Calculations**: Based on percentages and fixed amounts

### Deduction Types
1. **Percentage-based**: Protein, Moisture, Extra deductions
2. **Amount-based**: Bardana deductions
3. **Auto-calculated**: Dalali and Labour amounts based on configuration

### Status Tracking
1. **Truck Status**: Tracked via `truckout` field
2. **Delivery Type**: Managed through `PartialOrder` model
3. **OP/INOP Status**: Operational status tracking

This comprehensive model structure supports the complete weight bridge workflow from vehicle entry to final deduction calculations.
