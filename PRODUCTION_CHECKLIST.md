# Production Deployment Checklist - Finished Goods PDF Download Feature

## ✅ Pre-Deployment Verification (Completed)

### 1. Code Quality Checks
- ✅ **Python Syntax**: All Python files compile without errors
  - `views.py` - Valid ✓
  - `serializers.py` - Valid ✓
  - `models.py` - Valid ✓
- ✅ **No Linting Errors**: Frontend TypeScript files pass linting
- ✅ **Import Statements**: All required imports are present

### 2. Database Migrations
- ✅ **Migration Files Present**:
  - `0001_initial.py` - Initial model creation
  - `0002_merge_models.py` - Model merge
  - `0003_rename_finished_go_party_i_merged_idx_finished_go_party_i_5e6fb7_idx.py` - Index rename
  - `0004_add_bilti_image_fields.py` - **NEW: Bilti image fields**

- ✅ **Model Fields Match Migration**:
  - `bilti_image_path` (CharField, max_length=500, nullable)
  - `bilti_image_storage_type` (CharField, choices=['s3', 'local'], default='local')

### 3. Dependencies
- ✅ **All Required Packages in requirements.txt**:
  - `Django==5.2.5` ✓
  - `djangorestframework==3.14.0` ✓
  - `Pillow==11.3.0` ✓ (for image processing)
  - `reportlab==4.4.3` ✓ (for PDF generation)
  - `boto3==1.34.0` ✓ (for S3 storage)

### 4. Backend Code Review

#### Views.py - New Endpoint
- ✅ **Endpoint**: `download_pdf` (line 563-759)
- ✅ **URL Path**: `/api/v1/finished-goods/entries/{entry_id}/download-pdf/`
- ✅ **Method**: GET
- ✅ **Authentication**: Required (IsAuthenticated)
- ✅ **Features**:
  - Generates PDF with bill and bilti images
  - Supports both S3 and local storage
  - Proper error handling
  - Returns presigned URL for S3 or file response for local
  - Images scaled to fit A4 pages

#### Critical Fix Applied
- ✅ **Fixed**: Changed `entry.party_name` to `entry.party.particulars if entry.party else 'N/A'`
  - Line 604: Now correctly accesses the Party model relationship

#### Serializers.py
- ✅ **CompleteTruckOutSerializer**: Includes `bilti_image` field (optional)
- ✅ **Validation**: Proper validation for both bill and bilti images

#### URLs.py
- ✅ **Documentation Updated**: New endpoint documented in comments

### 5. Frontend Code Review
- ✅ **API Endpoint**: `downloadFinishedGoodsPDF` added to `finishedGoodsApi.ts`
- ✅ **Hook Export**: `useDownloadFinishedGoodsPDFMutation` exported from both:
  - `apiSlice.ts` (line 225)
  - `index.ts` (line 169)
- ✅ **UI Component**: Download button added to TruckOut.tsx
- ✅ **Handler**: `handleDownloadFinishedGoodsPDF` implemented with proper error handling

### 6. Storage Compatibility
- ✅ **S3 Storage**: 
  - PDF uploaded to `finished_goods_pdfs/{entry_id}.pdf`
  - Presigned URL generated (1 hour expiry)
  - Images fetched from S3 when needed
- ✅ **Local Storage**:
  - PDF returned as FileResponse
  - Images read from local filesystem

## 🚀 Deployment Steps

### Step 1: Backup Database
```bash
# On production server
pg_dump your_database > backup_$(date +%Y%m%d_%H%M%S).sql
```

### Step 2: Pull Latest Code
```bash
cd /path/to/mill-software-backend
git pull origin main  # or your production branch
```

### Step 3: Activate Virtual Environment
```bash
source venv/bin/activate
```

### Step 4: Install/Update Dependencies
```bash
pip install -r requirements.txt
```

### Step 5: Run Migrations
```bash
python manage.py migrate finished_goods
```

**Expected Output:**
```
Running migrations:
  Applying finished_goods.0004_add_bilti_image_fields... OK
```

### Step 6: Collect Static Files (if needed)
```bash
python manage.py collectstatic --noinput
```

### Step 7: Restart Application Server
```bash
# For Gunicorn
sudo systemctl restart gunicorn

# Or if using supervisor
sudo supervisorctl restart mill-software

# Or manual restart
pkill -HUP gunicorn
```

### Step 8: Verify Deployment
1. Check application logs:
   ```bash
   tail -f /path/to/logs/gunicorn.log
   ```

2. Test the new endpoint:
   ```bash
   # Replace with actual entry_id that has bill_image
   curl -X GET "https://your-domain.com/api/v1/finished-goods/entries/{entry_id}/download-pdf/" \
        -H "Authorization: Bearer YOUR_TOKEN"
   ```

3. Check frontend:
   - Navigate to Truck Out page
   - Verify Download button appears in Action column
   - Click Download button on an entry with bill image
   - Verify PDF downloads successfully

## ⚠️ Important Notes

### Database Migration
- **Migration 0004** adds two new fields to `finished_goods_entries` table
- **Non-breaking**: Fields are nullable, won't affect existing data
- **Safe to run**: No data loss risk

### Backward Compatibility
- ✅ Existing entries without bilti images will work fine
- ✅ Old API endpoints remain unchanged
- ✅ New endpoint is additive only

### Error Scenarios Handled
1. ✅ Entry not found → 404 error
2. ✅ No bill image → 404 error with message
3. ✅ S3 upload failure → 500 error with details
4. ✅ Image processing error → Logged and displayed in PDF
5. ✅ Missing bilti image → PDF generated with bill image only

### Performance Considerations
- PDF generation is synchronous (may take 2-5 seconds for large images)
- Consider adding caching if performance becomes an issue
- S3 presigned URLs expire after 1 hour

## 🔍 Post-Deployment Verification

### Backend Tests
```bash
# Test endpoint exists
python manage.py show_urls | grep download-pdf

# Check migrations applied
python manage.py showmigrations finished_goods
```

### Frontend Tests
1. Open browser console
2. Navigate to Truck Out page
3. Verify no console errors
4. Test download on entry with bill image
5. Test download on entry without bill image (should show "No bill")

## 📊 Monitoring

### Key Metrics to Watch
- PDF generation time
- S3 upload success rate
- Error rate on download endpoint
- Storage usage (if using local storage)

### Log Messages to Monitor
- `"PDF generation requested for entry: {entry_id}"`
- `"Error generating PDF for entry {pk}"`
- `"Error uploading PDF to S3"`
- `"Error fetching image from S3"`

## 🆘 Rollback Plan

If issues occur:

### Quick Rollback
```bash
# Revert to previous commit
git revert HEAD
git push origin main

# Restart server
sudo systemctl restart gunicorn
```

### Database Rollback (if needed)
```bash
# Revert migration
python manage.py migrate finished_goods 0003

# Note: This will drop bilti_image_path and bilti_image_storage_type columns
```

## ✅ Sign-Off

- [ ] Code reviewed and tested locally
- [ ] Database backup completed
- [ ] Migrations tested in staging environment
- [ ] Dependencies verified
- [ ] Deployment steps documented
- [ ] Rollback plan prepared
- [ ] Team notified of deployment

---

**Deployment Date**: _________________

**Deployed By**: _________________

**Production URL**: _________________

**Status**: _________________

