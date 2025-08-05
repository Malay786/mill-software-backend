# Comprehensive Test Script for Products, Purchase Orders & Order Items APIs

Write-Host "Testing Complete Agra Rollers API Suite" -ForegroundColor Green
Write-Host "=====================================" -ForegroundColor Green

# Test 1: Login to get access token
Write-Host "`n1. Getting Access Token..." -ForegroundColor Yellow

$loginData = @{
    email = "skm808478@gmail.com"
    password = "sk246810"
} | ConvertTo-Json

try {
    $loginResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/users/auth/login/" -Method POST -Body $loginData -ContentType "application/json"
    Write-Host "[OK] Login successful!" -ForegroundColor Green
    $accessToken = $loginResponse.access
    
    $headers = @{
        "Authorization" = "Bearer $accessToken"
        "Content-Type" = "application/json"
    }
    
    # PRODUCTS API TESTS
    Write-Host "`n=== PRODUCTS API TESTS ===" -ForegroundColor Cyan
    
    # Test 2: Create products
    Write-Host "`n2. Creating products..." -ForegroundColor Yellow
    
    $product1Data = @{
        name = "Wheat Grade A"
        hsn_code = "1001"
    } | ConvertTo-Json
    
    $product1Response = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/products/" -Method POST -Body $product1Data -Headers $headers
    Write-Host "[OK] Product 1 created: $($product1Response.data.name)" -ForegroundColor Green
    $product1Id = $product1Response.data.product_id
    
    $product2Data = @{
        name = "Rice Basmati"
        hsn_code = "1006"
    } | ConvertTo-Json
    
    $product2Response = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/products/" -Method POST -Body $product2Data -Headers $headers
    Write-Host "[OK] Product 2 created: $($product2Response.data.name)" -ForegroundColor Green
    $product2Id = $product2Response.data.product_id
    
    # Test 3: Get products list
    Write-Host "`n3. Getting products list..." -ForegroundColor Yellow
    $productsResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/products/" -Method GET -Headers $headers
    Write-Host "[OK] Products retrieved: $($productsResponse.data.count) products" -ForegroundColor Green
    
    # Test 4: Get products dropdown
    Write-Host "`n4. Getting products dropdown..." -ForegroundColor Yellow
    $productsDropdownResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/products/dropdown/" -Method GET -Headers $headers
    Write-Host "[OK] Products dropdown: $($productsDropdownResponse.data.Count) items" -ForegroundColor Green
    
    # SUPPLIERS (assume created from previous test)
    $suppliersResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/suppliers/" -Method GET -Headers $headers
    if ($suppliersResponse.data.count -eq 0) {
        Write-Host "Creating supplier for PO tests..." -ForegroundColor Yellow
        $supplierData = @{
            name = "Test Supplier for PO"
            license_no = "LIC999TEST"
            gst_no = "99TESTGST123F1Z9"
            mandi_samiti_name = "Test Mandi"
        } | ConvertTo-Json
        $supplierResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/suppliers/" -Method POST -Body $supplierData -Headers $headers
        $supplierId = $supplierResponse.data.supplier_id
    } else {
        $supplierId = $suppliersResponse.data.results[0].supplier_id
    }
    
    # PURCHASE ORDERS API TESTS
    Write-Host "`n=== PURCHASE ORDERS API TESTS ===" -ForegroundColor Cyan
    
    # Test 5: Create purchase order with items
    Write-Host "`n5. Creating purchase order with items..." -ForegroundColor Yellow
    
    $poData = @{
        po_no = "PO001TEST"
        supplier = $supplierId
        po_date = "2025-08-01"
        delivery_date = "2025-08-15"
        order_items = @(
            @{
                product = $product1Id
                quantity = 100.00
                rate = 25.50
            },
            @{
                product = $product2Id
                quantity = 50.00
                rate = 35.75
            }
        )
    } | ConvertTo-Json -Depth 3
    
    $poResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/purchase-orders/" -Method POST -Body $poData -Headers $headers
    Write-Host "[OK] Purchase Order created: $($poResponse.data.po_no)" -ForegroundColor Green
    Write-Host "Total Amount: $($poResponse.data.total_amount)" -ForegroundColor Cyan
    $poId = $poResponse.data.po_id
    
    # Test 6: Get purchase orders list
    Write-Host "`n6. Getting purchase orders list..." -ForegroundColor Yellow
    $posResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/purchase-orders/" -Method GET -Headers $headers
    Write-Host "[OK] Purchase Orders retrieved: $($posResponse.data.count) POs" -ForegroundColor Green
    Write-Host "Total PO Amount in system: $($posResponse.data.stats.total_amount)" -ForegroundColor Cyan
    
    # Test 7: Get specific PO with items
    Write-Host "`n7. Getting specific PO details..." -ForegroundColor Yellow
    $specificPoResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/purchase-orders/$poId/" -Method GET -Headers $headers
    Write-Host "[OK] PO details retrieved: $($specificPoResponse.data.order_items.Count) items" -ForegroundColor Green
    
    # Test 8: Add item to existing PO
    Write-Host "`n8. Adding item to existing PO..." -ForegroundColor Yellow
    # First create another product
    $product3Data = @{
        name = "Corn Yellow"
        hsn_code = "1005"
    } | ConvertTo-Json
    $product3Response = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/products/" -Method POST -Body $product3Data -Headers $headers
    $product3Id = $product3Response.data.product_id
    
    $newItemData = @{
        product = $product3Id
        quantity = 75.00
        rate = 22.25
    } | ConvertTo-Json
    
    $addItemResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/purchase-orders/$poId/items/" -Method POST -Body $newItemData -Headers $headers
    Write-Host "[OK] Item added to PO: $($addItemResponse.data.product_name)" -ForegroundColor Green
    
    # Test 9: Update PO status
    Write-Host "`n9. Updating PO status..." -ForegroundColor Yellow
    $statusData = @{
        status = "PARTIAL"
    } | ConvertTo-Json
    
    $statusResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/purchase-orders/$poId/status/" -Method PATCH -Body $statusData -Headers $headers
    Write-Host "[OK] PO status updated to: $($statusResponse.data.status)" -ForegroundColor Green
    
    # ORDER ITEMS API TESTS
    Write-Host "`n=== ORDER ITEMS API TESTS ===" -ForegroundColor Cyan
    
    # Test 10: Get all order items
    Write-Host "`n10. Getting all order items..." -ForegroundColor Yellow
    $itemsResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/order-items/" -Method GET -Headers $headers
    Write-Host "[OK] Order Items retrieved: $($itemsResponse.data.count) items" -ForegroundColor Green
    Write-Host "Total Items Value: $($itemsResponse.data.stats.total_value)" -ForegroundColor Cyan
    
    # Test 11: Create standalone order item
    Write-Host "`n11. Creating standalone order item..." -ForegroundColor Yellow
    # Create another PO first
    $po2Data = @{
        po_no = "PO002TEST"
        supplier = $supplierId
        po_date = "2025-08-02"
        delivery_date = "2025-08-16"
        order_items = @(
            @{
                product = $product1Id
                quantity = 25.00
                rate = 26.00
            }
        )
    } | ConvertTo-Json -Depth 3
    
    $po2Response = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/purchase-orders/" -Method POST -Body $po2Data -Headers $headers
    $po2Id = $po2Response.data.po_id
    
    $standaloneItemData = @{
        po = $po2Id
        product = $product2Id
        quantity = 30.00
        rate = 37.00
    } | ConvertTo-Json
    
    $standaloneItemResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/order-items/" -Method POST -Body $standaloneItemData -Headers $headers
    Write-Host "[OK] Standalone order item created" -ForegroundColor Green
    $itemId = $standaloneItemResponse.data.order_item_id
    
    # Test 12: Update order item
    Write-Host "`n12. Updating order item..." -ForegroundColor Yellow
    $updateItemData = @{
        quantity = 35.00
        rate = 36.50
    } | ConvertTo-Json
    
    $updateItemResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/order-items/$itemId/" -Method PATCH -Body $updateItemData -Headers $headers
    Write-Host "[OK] Order item updated: New total value = $($updateItemResponse.data.total_value)" -ForegroundColor Green
    
    # Test 13: Get analytics
    Write-Host "`n13. Getting order items analytics..." -ForegroundColor Yellow
    $analyticsResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/order-items/analytics/" -Method GET -Headers $headers
    Write-Host "[OK] Analytics retrieved:" -ForegroundColor Green
    Write-Host "  Total Items: $($analyticsResponse.data.total_items)" -ForegroundColor Cyan
    Write-Host "  Total Value: $($analyticsResponse.data.total_value)" -ForegroundColor Cyan
    Write-Host "  Unique Products: $($analyticsResponse.data.unique_products)" -ForegroundColor Cyan
    
    # Test 14: Get items by product
    Write-Host "`n14. Getting items by specific product..." -ForegroundColor Yellow
    $productItemsResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/order-items/by-product/$product1Id/" -Method GET -Headers $headers
    Write-Host "[OK] Items for product retrieved: $($productItemsResponse.data.Count) items" -ForegroundColor Green
    
    # Test 15: Get pending items
    Write-Host "`n15. Getting pending order items..." -ForegroundColor Yellow
    $pendingItemsResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/order-items/pending/" -Method GET -Headers $headers
    Write-Host "[OK] Pending items retrieved: $($pendingItemsResponse.data.count) items" -ForegroundColor Green
    
    # Test 16: Products HSN codes
    Write-Host "`n16. Getting HSN codes..." -ForegroundColor Yellow
    $hsnResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/products/hsn-codes/" -Method GET -Headers $headers
    Write-Host "[OK] HSN codes retrieved: $($hsnResponse.data.Count) unique codes" -ForegroundColor Green
    
    # Test 17: Search products
    Write-Host "`n17. Searching products..." -ForegroundColor Yellow
    $searchProductsResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/products/search/?q=wheat" -Method GET -Headers $headers
    Write-Host "[OK] Product search completed: $($searchProductsResponse.data.Count) results" -ForegroundColor Green
    
    # Test 18: Search purchase orders
    Write-Host "`n18. Searching purchase orders..." -ForegroundColor Yellow
    $searchPOsResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/purchase-orders/?search=PO001" -Method GET -Headers $headers
    Write-Host "[OK] PO search completed: $($searchPOsResponse.data.count) results" -ForegroundColor Green
    
    Write-Host "`nAll API tests completed successfully!" -ForegroundColor Green
    
    # Display comprehensive summary
    Write-Host "`n=============== TEST SUMMARY ===============" -ForegroundColor Yellow
    Write-Host "PRODUCTS API:" -ForegroundColor White
    Write-Host "- [OK] Create products (3 created)" -ForegroundColor Green
    Write-Host "- [OK] List products" -ForegroundColor Green
    Write-Host "- [OK] Products dropdown" -ForegroundColor Green
    Write-Host "- [OK] HSN codes list" -ForegroundColor Green
    Write-Host "- [OK] Search products" -ForegroundColor Green
    
    Write-Host "`nPURCHASE ORDERS API:" -ForegroundColor White
    Write-Host "- [OK] Create PO with nested items (2 POs created)" -ForegroundColor Green
    Write-Host "- [OK] List POs with stats" -ForegroundColor Green
    Write-Host "- [OK] Get PO details with items" -ForegroundColor Green
    Write-Host "- [OK] Add item to existing PO" -ForegroundColor Green
    Write-Host "- [OK] Update PO status" -ForegroundColor Green
    Write-Host "- [OK] Search POs" -ForegroundColor Green
    
    Write-Host "`nORDER ITEMS API:" -ForegroundColor White
    Write-Host "- [OK] List all order items with stats" -ForegroundColor Green
    Write-Host "- [OK] Create standalone order item" -ForegroundColor Green
    Write-Host "- [OK] Update order item" -ForegroundColor Green
    Write-Host "- [OK] Get analytics data" -ForegroundColor Green
    Write-Host "- [OK] Get items by product" -ForegroundColor Green
    Write-Host "- [OK] Get pending items" -ForegroundColor Green
    
    Write-Host "`nFinal Statistics:" -ForegroundColor Yellow
    Write-Host "- Products Created: 3" -ForegroundColor Cyan
    Write-Host "- Purchase Orders Created: 2" -ForegroundColor Cyan
    Write-Host "- Order Items Created: 5" -ForegroundColor Cyan
    Write-Host "- Total System Value: $($analyticsResponse.data.total_value)" -ForegroundColor Cyan
    
} catch {
    Write-Host "[ERROR] Error occurred: $($_.Exception.Message)" -ForegroundColor Red
    if ($_.Exception.Response) {
        $reader = New-Object System.IO.StreamReader($_.Exception.Response.GetResponseStream())
        $responseBody = $reader.ReadToEnd()
        Write-Host "Response body: $responseBody" -ForegroundColor Red
    }
}

Write-Host "`n============= API ENDPOINTS REFERENCE =============" -ForegroundColor Cyan
Write-Host "PRODUCTS API:" -ForegroundColor White
Write-Host "- GET/POST   /api/v1/products/" -ForegroundColor Gray
Write-Host "- GET        /api/v1/products/dropdown/" -ForegroundColor Gray
Write-Host "- GET        /api/v1/products/hsn-codes/" -ForegroundColor Gray
Write-Host "- GET        /api/v1/products/search/?q=term" -ForegroundColor Gray

Write-Host "`nPURCHASE ORDERS API:" -ForegroundColor White
Write-Host "- GET/POST   /api/v1/purchase-orders/" -ForegroundColor Gray
Write-Host "- GET        /api/v1/purchase-orders/{id}/" -ForegroundColor Gray
Write-Host "- PATCH      /api/v1/purchase-orders/{id}/status/" -ForegroundColor Gray
Write-Host "- POST       /api/v1/purchase-orders/{id}/items/" -ForegroundColor Gray

Write-Host "`nORDER ITEMS API:" -ForegroundColor White
Write-Host "- GET/POST   /api/v1/order-items/" -ForegroundColor Gray
Write-Host "- GET        /api/v1/order-items/analytics/" -ForegroundColor Gray
Write-Host "- GET        /api/v1/order-items/pending/" -ForegroundColor Gray
Write-Host "- GET        /api/v1/order-items/by-product/{id}/" -ForegroundColor Gray