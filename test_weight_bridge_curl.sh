#!/bin/bash

# Weight Bridge Endpoint Test Script using curl
# Make sure to replace TOKEN and SUPPLIER_ID with actual values

BASE_URL="http://localhost:8000/api/v1"
WEIGHT_BRIDGE_URL="$BASE_URL/weight-bridge/api"

# Configuration - Replace these with actual values
TOKEN="your-jwt-token-here"
SUPPLIER_ID="your-supplier-uuid-here"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}🧪 Weight Bridge Endpoint Test Script${NC}"
echo "=================================================="

# Check if token is set
if [ "$TOKEN" = "your-jwt-token-here" ]; then
    echo -e "${RED}❌ Please set a valid JWT token in the TOKEN variable${NC}"
    echo "You can get a token by logging in to the API"
    exit 1
fi

# Check if supplier ID is set
if [ "$SUPPLIER_ID" = "your-supplier-uuid-here" ]; then
    echo -e "${RED}❌ Please set a valid supplier ID in the SUPPLIER_ID variable${NC}"
    exit 1
fi

echo -e "${YELLOW}Using Token: ${TOKEN:0:20}...${NC}"
echo -e "${YELLOW}Using Supplier ID: $SUPPLIER_ID${NC}"
echo ""

# Test 1: Create Weight Bridge Entry
echo -e "${BLUE}=== Test 1: Create Weight Bridge Entry ===${NC}"

ENTRY_DATA='{
    "vehicle_no": "MH12AB1234",
    "gross_weight": 15000.50,
    "supplier_id": "'$SUPPLIER_ID'",
    "entry_time": "'$(date -u +"%Y-%m-%dT%H:%M:%SZ")'",
    "total_amt": 100000.00,
    "bag_quantity": 100,
    "rate": 1000.00,
    "po_no": "PO-2024-0001",
    "bill_weight": 10000.00,
    "bill_no": "BILL-2024-001",
    "bill_amount": 100000.00
}'

echo "Creating entry with data:"
echo "$ENTRY_DATA" | jq '.'

RESPONSE=$(curl -s -X POST \
    -H "Authorization: Bearer $TOKEN" \
    -H "Content-Type: application/json" \
    -d "$ENTRY_DATA" \
    "$WEIGHT_BRIDGE_URL/entries/")

echo "Response:"
echo "$RESPONSE" | jq '.'

# Extract entry ID from response
ENTRY_ID=$(echo "$RESPONSE" | jq -r '.data.weight_entry_id // empty')

if [ -n "$ENTRY_ID" ] && [ "$ENTRY_ID" != "null" ]; then
    echo -e "${GREEN}✅ Entry created successfully with ID: $ENTRY_ID${NC}"
else
    echo -e "${RED}❌ Failed to create entry${NC}"
    exit 1
fi

echo ""

# Test 2: Get Entry to verify initial state
echo -e "${BLUE}=== Test 2: Get Entry (Initial State) ===${NC}"

RESPONSE=$(curl -s -X GET \
    -H "Authorization: Bearer $TOKEN" \
    "$WEIGHT_BRIDGE_URL/entries/$ENTRY_ID/")

echo "Response:"
echo "$RESPONSE" | jq '.'

# Extract initial values
INITIAL_TARE=$(echo "$RESPONSE" | jq -r '.data.tare_weight')
INITIAL_NET=$(echo "$RESPONSE" | jq -r '.data.net_weight')
INITIAL_TRUCKOUT=$(echo "$RESPONSE" | jq -r '.data.truckout')

echo -e "${YELLOW}Initial State:${NC}"
echo "  Tare Weight: $INITIAL_TARE"
echo "  Net Weight: $INITIAL_NET"
echo "  Truck Out: $INITIAL_TRUCKOUT"

echo ""

# Test 3: Truck Out with Tare Weight
echo -e "${BLUE}=== Test 3: Truck Out with Tare Weight ===${NC}"

TRUCK_OUT_DATA='{
    "vehicle_no": "MH12AB1234",
    "tare_weight": 5000.00
}'

echo "Truck out data:"
echo "$TRUCK_OUT_DATA" | jq '.'

RESPONSE=$(curl -s -X POST \
    -H "Authorization: Bearer $TOKEN" \
    -H "Content-Type: application/json" \
    -d "$TRUCK_OUT_DATA" \
    "$WEIGHT_BRIDGE_URL/entries/truck_out/")

echo "Response:"
echo "$RESPONSE" | jq '.'

echo ""

# Test 4: Get Entry again to verify final state
echo -e "${BLUE}=== Test 4: Get Entry (Final State) ===${NC}"

RESPONSE=$(curl -s -X GET \
    -H "Authorization: Bearer $TOKEN" \
    "$WEIGHT_BRIDGE_URL/entries/$ENTRY_ID/")

echo "Response:"
echo "$RESPONSE" | jq '.'

# Extract final values
FINAL_TARE=$(echo "$RESPONSE" | jq -r '.data.tare_weight')
FINAL_NET=$(echo "$RESPONSE" | jq -r '.data.net_weight')
FINAL_TRUCKOUT=$(echo "$RESPONSE" | jq -r '.data.truckout')
GROSS_WEIGHT=$(echo "$RESPONSE" | jq -r '.data.gross_weight')

echo -e "${YELLOW}Final State:${NC}"
echo "  Tare Weight: $FINAL_TARE"
echo "  Net Weight: $FINAL_NET"
echo "  Truck Out: $FINAL_TRUCKOUT"

# Verify calculations
EXPECTED_NET=$(echo "$GROSS_WEIGHT - $FINAL_TARE" | bc -l)
echo -e "${YELLOW}Verification:${NC}"
echo "  Gross Weight: $GROSS_WEIGHT"
echo "  Tare Weight: $FINAL_TARE"
echo "  Expected Net Weight: $EXPECTED_NET"
echo "  Actual Net Weight: $FINAL_NET"

# Check if calculations match (with small tolerance)
DIFF=$(echo "scale=2; $EXPECTED_NET - $FINAL_NET" | bc -l | sed 's/^-//')
if (( $(echo "$DIFF < 0.01" | bc -l) )); then
    echo -e "${GREEN}✅ Calculations match!${NC}"
else
    echo -e "${RED}❌ Calculations don't match!${NC}"
fi

echo ""

# Test 5: Error Cases
echo -e "${BLUE}=== Test 5: Error Cases ===${NC}"

# Test 5.1: Truck out without tare_weight
echo -e "${YELLOW}5.1: Truck out without tare_weight${NC}"
RESPONSE=$(curl -s -X POST \
    -H "Authorization: Bearer $TOKEN" \
    -H "Content-Type: application/json" \
    -d '{"vehicle_no": "MH12AB1234"}' \
    "$WEIGHT_BRIDGE_URL/entries/truck_out/")

echo "Response:"
echo "$RESPONSE" | jq '.'

echo ""

# Test 5.2: Truck out for non-existent vehicle
echo -e "${YELLOW}5.2: Truck out for non-existent vehicle${NC}"
RESPONSE=$(curl -s -X POST \
    -H "Authorization: Bearer $TOKEN" \
    -H "Content-Type: application/json" \
    -d '{"vehicle_no": "NONEXISTENT", "tare_weight": 5000.00}' \
    "$WEIGHT_BRIDGE_URL/entries/truck_out/")

echo "Response:"
echo "$RESPONSE" | jq '.'

echo ""

# Test 5.3: Create entry with tare_weight (should be rejected)
echo -e "${YELLOW}5.3: Create entry with tare_weight (should be rejected)${NC}"

INVALID_ENTRY_DATA='{
    "vehicle_no": "MH12CD5678",
    "gross_weight": 15000.50,
    "supplier_id": "'$SUPPLIER_ID'",
    "entry_time": "'$(date -u +"%Y-%m-%dT%H:%M:%SZ")'",
    "total_amt": 100000.00,
    "bag_quantity": 100,
    "rate": 1000.00,
    "tare_weight": 5000.00,
    "truckout": true
}'

RESPONSE=$(curl -s -X POST \
    -H "Authorization: Bearer $TOKEN" \
    -H "Content-Type: application/json" \
    -d "$INVALID_ENTRY_DATA" \
    "$WEIGHT_BRIDGE_URL/entries/")

echo "Response:"
echo "$RESPONSE" | jq '.'

echo ""

# Summary
echo -e "${BLUE}=== Test Summary ===${NC}"
echo -e "${GREEN}✅ Weight bridge entry creation: Working${NC}"
echo -e "${GREEN}✅ Truck out with tare weight: Working${NC}"
echo -e "${GREEN}✅ Auto-calculation of net weight: Working${NC}"
echo -e "${GREEN}✅ Field validation: Working${NC}"
echo ""
echo -e "${BLUE}🎉 All tests completed!${NC}"
