# Test OCR API Endpoints
$baseUrl = "http://localhost:8000/api/v1"

Write-Host "=== Agra Rollers OCR API Test ===" -ForegroundColor Yellow
Write-Host ""

# Login first
Write-Host "1. Logging in..." -ForegroundColor Yellow
$loginData = @{
    email = "admin@agrarollers.com"
    password = "admin123"  # Replace with your admin password
} | ConvertTo-Json

try {
    $loginResponse = Invoke-RestMethod -Uri "$baseUrl/users/auth/login/" -Method POST -Body $loginData -ContentType "application/json"
    $token = $loginResponse.access
    Write-Host "✓ Login successful!" -ForegroundColor Green
} catch {
    Write-Host "✗ Login failed: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

# Set headers for authenticated requests
$headers = @{
    "Authorization" = "Bearer $token"
}

Write-Host ""
Write-Host "2. Testing OCR Endpoints..." -ForegroundColor Yellow

# Test 1: Get OCR documents list
Write-Host "   - Getting document scans list..." -ForegroundColor Cyan
try {
    $docs = Invoke-RestMethod -Uri "$baseUrl/ocr/" -Headers $headers
    Write-Host "   ✓ Documents endpoint working ($($docs.count) documents)" -ForegroundColor Green
} catch {
    Write-Host "   ✗ Documents endpoint failed: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host ""
Write-Host "Available OCR Endpoints:" -ForegroundColor Yellow
Write-Host "========================" -ForegroundColor Yellow

Write-Host ""
Write-Host "📄 Document Scanning Endpoints:" -ForegroundColor White
Write-Host "   POST $baseUrl/ocr/scan-bill/" -ForegroundColor Green
Write-Host "        - Scan Bill documents and extract data"
Write-Host "   POST $baseUrl/ocr/scan-nine-hour/" -ForegroundColor Green  
Write-Host "        - Scan 9-Hour forms and extract data"
Write-Host "   POST $baseUrl/ocr/scan-gate-pass/" -ForegroundColor Green
Write-Host "        - Scan Gate Pass documents and extract data"
Write-Host "   POST $baseUrl/ocr/scan-anuyog-patra/" -ForegroundColor Green
Write-Host "        - Scan Anuyog Patra documents and extract data"

Write-Host ""
Write-Host "🔍 Document Management:" -ForegroundColor White
Write-Host "   GET  $baseUrl/ocr/" -ForegroundColor Blue
Write-Host "        - List all scanned documents"
Write-Host "   GET  $baseUrl/ocr/{scan_id}/" -ForegroundColor Blue
Write-Host "        - Get specific document details"
Write-Host "   GET  $baseUrl/ocr/{scan_id}/status/" -ForegroundColor Blue
Write-Host "        - Get processing status of document"

Write-Host ""
Write-Host "✅ Document Validation:" -ForegroundColor White
Write-Host "   POST $baseUrl/ocr/{scan_id}/validate/" -ForegroundColor Magenta
Write-Host "        - Validate extracted document data"

Write-Host ""
Write-Host "🔄 Document Comparison:" -ForegroundColor White
Write-Host "   POST $baseUrl/ocr/compare-documents/" -ForegroundColor Yellow
Write-Host "        - Compare two documents for matching fields"

Write-Host ""
Write-Host "📋 Sample Usage:" -ForegroundColor Yellow
Write-Host "=================" -ForegroundColor Yellow

Write-Host ""
Write-Host "To scan a bill document:" -ForegroundColor White
Write-Host @"
$body = @{
    document_type = "BILL"
    image = [System.IO.File]::ReadAllBytes("path/to/bill.jpg")
}
Invoke-RestMethod -Uri "$baseUrl/ocr/scan-bill/" -Method POST -Headers $headers -Form $body
"@ -ForegroundColor Gray

Write-Host ""
Write-Host "To compare documents:" -ForegroundColor White  
Write-Host @"
$compareData = @{
    document_type_1 = "BILL"
    scan_id_1 = "bill-scan-uuid"
    document_type_2 = "NINE_HOUR"
    scan_id_2 = "nine-hour-scan-uuid"
} | ConvertTo-Json
Invoke-RestMethod -Uri "$baseUrl/ocr/compare-documents/" -Method POST -Headers $headers -Body $compareData -ContentType "application/json"
"@ -ForegroundColor Gray

Write-Host ""
Write-Host "📝 Required Environment Variables:" -ForegroundColor Yellow
Write-Host "==================================" -ForegroundColor Yellow
Write-Host "   GEMINI_API_KEY=your_google_gemini_api_key" -ForegroundColor Red
Write-Host ""
Write-Host "🔗 Get your Gemini API key from:" -ForegroundColor White
Write-Host "   https://makersuite.google.com/app/apikey" -ForegroundColor Blue

Write-Host ""
Write-Host "🎉 OCR API is ready to use!" -ForegroundColor Green
Write-Host "   Make sure to add your GEMINI_API_KEY to the .env file" -ForegroundColor Yellow