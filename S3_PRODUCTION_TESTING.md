# S3 Production Testing Guide

## Overview

This guide helps you test the S3 integration before deploying to production to ensure all functionality works correctly.

## Pre-Production Checklist

### 1. AWS Configuration
```bash
# Environment variables for production
USE_S3_STORAGE=True
AWS_ACCESS_KEY_ID=your_production_access_key
AWS_SECRET_ACCESS_KEY=your_production_secret_key
AWS_STORAGE_BUCKET_NAME=your_production_bucket
AWS_S3_REGION_NAME=us-east-1
```

### 2. S3 Bucket Setup
- [ ] Bucket exists and is accessible
- [ ] Proper IAM permissions configured
- [ ] CORS settings if needed for direct uploads
- [ ] Lifecycle policies configured (optional)

### 3. IAM Permissions Required
```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "s3:PutObject",
                "s3:GetObject",
                "s3:DeleteObject",
                "s3:ListBucket"
            ],
            "Resource": [
                "arn:aws:s3:::your-bucket-name",
                "arn:aws:s3:::your-bucket-name/*"
            ]
        }
    ]
}
```

## Testing Scenarios

### Test 1: Image Upload to S3
**Steps:**
1. Set `USE_S3_STORAGE=True`
2. Upload a document image
3. Check S3 bucket for the file
4. Verify file naming: `session_images/{session_id}_{doc_type}.{ext}`

**Expected Result:**
- Image appears in S3 bucket
- No errors in logs
- File has correct content type

### Test 2: PDF Generation with S3 Images
**Steps:**
1. Upload multiple documents (bill, 9r, gatepass for UP vehicle)
2. Create weight bridge entry
3. Check if PDF is generated and uploaded to S3
4. Verify session images are deleted from S3

**Expected Result:**
- PDF appears in S3: `entry_pdfs/{entry_id}.pdf`
- Session images are deleted from S3
- PDF contains all uploaded documents

### Test 3: Error Handling
**Steps:**
1. Test with invalid AWS credentials
2. Test with non-existent bucket
3. Test with insufficient permissions

**Expected Result:**
- Proper error messages returned
- No application crashes
- Graceful degradation

## Production Deployment Steps

### 1. Environment Setup
```bash
# Production environment variables
export USE_S3_STORAGE=True
export AWS_ACCESS_KEY_ID=your_production_key
export AWS_SECRET_ACCESS_KEY=your_production_secret
export AWS_STORAGE_BUCKET_NAME=your_production_bucket
export AWS_S3_REGION_NAME=us-east-1
```

### 2. Application Restart
```bash
# Restart Django application
sudo systemctl restart your-django-app
# or
docker-compose restart
```

### 3. Verification
```bash
# Check logs for S3 connection
tail -f /var/log/django/app.log | grep -i s3

# Test S3 connectivity
python manage.py shell
>>> from apps.core.storage import image_storage_service
>>> print(f"S3 enabled: {image_storage_service.use_s3}")
>>> print(f"Bucket: {image_storage_service.bucket_name}")
```

## Monitoring and Logging

### Key Log Messages to Monitor
```python
# Successful operations
logger.info(f"Image saved to S3: {s3_key}")
logger.info(f"PDF created and uploaded to S3: {s3_key}")

# Error operations
logger.error(f"S3 upload failed - Code: {error_code}, Message: {error_message}")
logger.error("AWS credentials not found")
logger.error(f"Error in S3 PDF creation: {str(e)}")
```

### CloudWatch Metrics (Optional)
- S3 PUT requests
- S3 GET requests
- S3 DELETE requests
- Error rates
- Latency

## Troubleshooting

### Common Issues

#### 1. "NoCredentialsError"
**Cause:** AWS credentials not configured
**Solution:** Check environment variables and IAM roles

#### 2. "AccessDenied"
**Cause:** Insufficient S3 permissions
**Solution:** Verify IAM policy includes required actions

#### 3. "NoSuchBucket"
**Cause:** Bucket doesn't exist or wrong name
**Solution:** Check bucket name and region

#### 4. "InvalidAccessKeyId"
**Cause:** Incorrect access key
**Solution:** Verify AWS credentials

### Debug Commands
```bash
# Test S3 connectivity
aws s3 ls s3://your-bucket-name/

# Test file upload
aws s3 cp test.jpg s3://your-bucket-name/test.jpg

# Check bucket contents
aws s3 ls s3://your-bucket-name/session_images/
aws s3 ls s3://your-bucket-name/entry_pdfs/
```

## Performance Considerations

### 1. File Sizes
- Monitor image file sizes
- Consider compression for large images
- Set appropriate S3 storage class

### 2. Network Latency
- S3 operations add network overhead
- Consider regional S3 buckets
- Monitor upload/download times

### 3. Cost Optimization
- Use S3 lifecycle policies
- Monitor storage costs
- Consider S3 Intelligent Tiering

## Security Best Practices

### 1. IAM Roles
- Use IAM roles instead of access keys when possible
- Follow principle of least privilege
- Rotate access keys regularly

### 2. Bucket Security
- Enable bucket encryption
- Configure bucket policies
- Use VPC endpoints if needed

### 3. File Access
- Use presigned URLs for downloads
- Set appropriate content types
- Validate file types before upload

## Rollback Plan

### If S3 Issues Occur
1. **Immediate:** Set `USE_S3_STORAGE=False` to fall back to local storage
2. **Investigation:** Check logs and S3 configuration
3. **Fix:** Resolve S3 issues
4. **Test:** Verify functionality
5. **Restore:** Set `USE_S3_STORAGE=True` again

### Data Migration
```bash
# If needed, migrate existing local files to S3
aws s3 sync media/session_images/ s3://your-bucket/session_images/
aws s3 sync media/entry_pdfs/ s3://your-bucket/entry_pdfs/
```

## Success Criteria

✅ **All image uploads work correctly**  
✅ **PDF generation works with S3 images**  
✅ **Session cleanup works properly**  
✅ **Error handling is robust**  
✅ **Performance is acceptable**  
✅ **Costs are within budget**  
✅ **Security requirements are met**  

## Support

If you encounter issues:
1. Check application logs
2. Verify AWS configuration
3. Test S3 connectivity manually
4. Review this troubleshooting guide
5. Contact AWS support if needed
