# Test script for Agra Rollers API endpoints

Write-Host "Testing Agra Rollers API Endpoints" -ForegroundColor Green
Write-Host "=================================" -ForegroundColor Green

# Test 1: Login endpoint
Write-Host "`n1. Testing Login Endpoint..." -ForegroundColor Yellow

$loginData = @{
    email = "skm808478@gmail.com"
    password = "sk246810"
} | ConvertTo-Json

try {
    $loginResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/users/auth/login/" -Method POST -Body $loginData -ContentType "application/json"
    Write-Host "✅ Login successful!" -ForegroundColor Green
    Write-Host "Access Token (first 50 chars): $($loginResponse.access.Substring(0,50))..." -ForegroundColor Cyan
    Write-Host "Refresh Token (first 50 chars): $($loginResponse.refresh.Substring(0,50))..." -ForegroundColor Cyan
    
    # Store the access token for subsequent requests
    $accessToken = $loginResponse.access
    
    # Test 2: Get Users List
    Write-Host "`n2. Testing Get Users List..." -ForegroundColor Yellow
    
    $headers = @{
        "Authorization" = "Bearer $accessToken"
        "Content-Type" = "application/json"
    }
    
    $usersResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/users/" -Method GET -Headers $headers
    Write-Host "✅ Users list retrieved successfully!" -ForegroundColor Green
    Write-Host "Total users: $($usersResponse.count)" -ForegroundColor Cyan
    
    # Test 3: Get Current User Details
    Write-Host "`n3. Testing Get User Details..." -ForegroundColor Yellow
    
    if ($usersResponse.results.Count -gt 0) {
        $userId = $usersResponse.results[0].user_id
        $userResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/users/$userId/" -Method GET -Headers $headers
        Write-Host "✅ User details retrieved successfully!" -ForegroundColor Green
        Write-Host "User: $($userResponse.name) ($($userResponse.email))" -ForegroundColor Cyan
        Write-Host "Role: $($userResponse.role)" -ForegroundColor Cyan
    }
    
    Write-Host "`n🎉 All tests passed! API is working correctly." -ForegroundColor Green
    
} catch {
    Write-Host "❌ Error occurred: $($_.Exception.Message)" -ForegroundColor Red
    if ($_.Exception.Response) {
        $reader = New-Object System.IO.StreamReader($_.Exception.Response.GetResponseStream())
        $responseBody = $reader.ReadToEnd()
        Write-Host "Response body: $responseBody" -ForegroundColor Red
    }
}

Write-Host "`nAPI Base URL: http://localhost:8000/api/v1/" -ForegroundColor Cyan
Write-Host "Admin Panel: http://localhost:8000/admin/" -ForegroundColor Cyan