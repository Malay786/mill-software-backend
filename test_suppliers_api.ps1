# Test script for Suppliers API endpoints

Write-Host "Testing Suppliers API Endpoints" -ForegroundColor Green
Write-Host "===============================" -ForegroundColor Green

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
    
    # Test 2: Create a new supplier
    Write-Host "`n2. Creating a new supplier..." -ForegroundColor Yellow
    
    $supplierData = @{
        name = "ABC Grains Pvt Ltd"
        license_no = "LIC001ABC"
        gst_no = "01ABCDE1234F1Z5"
        mandi_samiti_name = "Delhi Mandi Samiti"
        address = "123 Main Street, Delhi, India"
        phone = "9876543210"
    } | ConvertTo-Json
    
    $supplierResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/suppliers/" -Method POST -Body $supplierData -Headers $headers
    Write-Host "[OK] Supplier created successfully!" -ForegroundColor Green
    Write-Host "Supplier ID: $($supplierResponse.data.supplier_id)" -ForegroundColor Cyan
    Write-Host "Name: $($supplierResponse.data.name)" -ForegroundColor Cyan
    
    $supplierId = $supplierResponse.data.supplier_id
    
    # Test 3: Create another supplier
    Write-Host "`n3. Creating another supplier..." -ForegroundColor Yellow
    
    $supplier2Data = @{
        name = "XYZ Trading Company"
        license_no = "LIC002XYZ"
        gst_no = "02XYZAB1234F1Z6"
        mandi_samiti_name = "Mumbai Mandi Samiti"
        address = "456 Trade Avenue, Mumbai, India"
        phone = "9876543211"
    } | ConvertTo-Json
    
    $supplier2Response = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/suppliers/" -Method POST -Body $supplier2Data -Headers $headers
    Write-Host "[OK] Second supplier created successfully!" -ForegroundColor Green
    
    # Test 4: Get all suppliers
    Write-Host "`n4. Getting all suppliers..." -ForegroundColor Yellow
    
    $suppliersResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/suppliers/" -Method GET -Headers $headers
    Write-Host "[OK] Suppliers list retrieved!" -ForegroundColor Green
    Write-Host "Total suppliers: $($suppliersResponse.data.count)" -ForegroundColor Cyan
    
    # Test 5: Get specific supplier
    Write-Host "`n5. Getting specific supplier details..." -ForegroundColor Yellow
    
    $specificSupplierResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/suppliers/$supplierId/" -Method GET -Headers $headers
    Write-Host "[OK] Supplier details retrieved!" -ForegroundColor Green
    Write-Host "Name: $($specificSupplierResponse.data.name)" -ForegroundColor Cyan
    Write-Host "License: $($specificSupplierResponse.data.license_no)" -ForegroundColor Cyan
    
    # Test 6: Update supplier
    Write-Host "`n6. Updating supplier..." -ForegroundColor Yellow
    
    $updateData = @{
        phone = "9876543999"
        address = "Updated Address, 789 New Street, Delhi, India"
    } | ConvertTo-Json
    
    $updateResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/suppliers/$supplierId/" -Method PATCH -Body $updateData -Headers $headers
    Write-Host "[OK] Supplier updated successfully!" -ForegroundColor Green
    Write-Host "Updated phone: $($updateResponse.data.phone)" -ForegroundColor Cyan
    
    # Test 7: Search suppliers
    Write-Host "`n7. Searching suppliers..." -ForegroundColor Yellow
    
    $searchResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/suppliers/search/?q=ABC" -Method GET -Headers $headers
    Write-Host "[OK] Search completed!" -ForegroundColor Green
    Write-Host "Search results count: $($searchResponse.data.Count)" -ForegroundColor Cyan
    
    # Test 8: Get suppliers dropdown
    Write-Host "`n8. Getting suppliers dropdown..." -ForegroundColor Yellow
    
    $dropdownResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/suppliers/dropdown/" -Method GET -Headers $headers
    Write-Host "[OK] Dropdown data retrieved!" -ForegroundColor Green
    Write-Host "Dropdown items count: $($dropdownResponse.data.Count)" -ForegroundColor Cyan
    
    # Test 9: Test filtering
    Write-Host "`n9. Testing filtering by mandi samiti..." -ForegroundColor Yellow
    
    $filterResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/suppliers/?mandi_samiti_name=Delhi%20Mandi%20Samiti" -Method GET -Headers $headers
    Write-Host "[OK] Filtering completed!" -ForegroundColor Green
    Write-Host "Filtered results: $($filterResponse.data.count)" -ForegroundColor Cyan
    
    Write-Host "`nAll supplier tests passed! API is working correctly." -ForegroundColor Green
    
    # Display summary
    Write-Host "`nTest Summary:" -ForegroundColor Yellow
    Write-Host "- [OK] Login successful" -ForegroundColor Green
    Write-Host "- [OK] Create suppliers (2 created)" -ForegroundColor Green
    Write-Host "- [OK] List suppliers" -ForegroundColor Green
    Write-Host "- [OK] Get supplier details" -ForegroundColor Green
    Write-Host "- [OK] Update supplier" -ForegroundColor Green
    Write-Host "- [OK] Search suppliers" -ForegroundColor Green
    Write-Host "- [OK] Dropdown data" -ForegroundColor Green
    Write-Host "- [OK] Filter suppliers" -ForegroundColor Green
    
} catch {
    Write-Host "[ERROR] Error occurred: $($_.Exception.Message)" -ForegroundColor Red
    if ($_.Exception.Response) {
        $reader = New-Object System.IO.StreamReader($_.Exception.Response.GetResponseStream())
        $responseBody = $reader.ReadToEnd()
        Write-Host "Response body: $responseBody" -ForegroundColor Red
    }
}

Write-Host "`nSuppliers API Endpoints:" -ForegroundColor Cyan
Write-Host "- GET    /api/v1/suppliers/                     - List all suppliers" -ForegroundColor White
Write-Host "- POST   /api/v1/suppliers/                     - Create new supplier" -ForegroundColor White
Write-Host "- GET    /api/v1/suppliers/{id}/                - Get supplier details" -ForegroundColor White
Write-Host "- PATCH  /api/v1/suppliers/{id}/               - Update supplier" -ForegroundColor White
Write-Host "- DELETE /api/v1/suppliers/{id}/               - Delete supplier" -ForegroundColor White
Write-Host "- GET    /api/v1/suppliers/dropdown/           - Get dropdown data" -ForegroundColor White
Write-Host "- GET    /api/v1/suppliers/search/?q=term      - Search suppliers" -ForegroundColor White