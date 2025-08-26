# S3 Integration for Image Storage and PDF Generation

## Overview

The system now supports both local storage (development) and AWS S3 storage (production) for document images and generated PDFs. This provides scalability and reliability for production environments.

## Configuration

### Environment Variables

Add these variables to your `.env` file:

```bash
# File Storage Configuration
# =========================

# Storage Type (False for local development, True for S3 production)
USE_S3_STORAGE=False

# AWS S3 Configuration (only used when USE_S3_STORAGE=True)
AWS_ACCESS_KEY_ID=your_aws_access_key_id
AWS_SECRET_ACCESS_KEY=your_aws_secret_access_key
AWS_STORAGE_BUCKET_NAME=your_s3_bucket_name
AWS_S3_REGION_NAME=us-east-1
```

### Development vs Production

#### Development (Local Storage)
```bash
USE_S3_STORAGE=False
```
- Images stored in: `media/session_images/`
- PDFs stored in: `media/entry_pdfs/`
- No AWS credentials needed

#### Production (S3 Storage)
```bash
USE_S3_STORAGE=True
AWS_ACCESS_KEY_ID=your_key
AWS_SECRET_ACCESS_KEY=your_secret
AWS_STORAGE_BUCKET_NAME=your_bucket
AWS_S3_REGION_NAME=us-east-1
```
- Images stored in: `s3://your_bucket/session_images/`
- PDFs stored in: `s3://your_bucket/entry_pdfs/`
- Requires AWS credentials and bucket

## Implementation Details

### Storage Service (`apps/core/storage.py`)

The `ImageStorageService` class automatically detects the storage type and handles:

1. **Image Upload**: Saves images with naming pattern `{session_id}_{doc_type}.{extension}`
2. **PDF Generation**: Creates PDFs from session images
3. **File Management**: Lists, downloads, and deletes files
4. **Cleanup**: Removes individual images after PDF creation

### Key Methods

#### `save_image(session_id, doc_type, image_file)`
- **Local**: Saves to `media/session_images/`
- **S3**: Uploads to `s3://bucket/session_images/`

#### `create_pdf_from_images(entry_id, session_id, is_up_vehicle)`
- **Local**: Creates PDF in `media/entry_pdfs/`
- **S3**: Creates PDF locally, uploads to S3, then deletes local copy

#### `get_session_images(session_id)`
- **Local**: Scans local directory
- **S3**: Lists objects with session prefix

#### `download_pdf(entry_id)`
- **Local**: Returns file directly
- **S3**: Returns presigned URL (expires in 1 hour)

## S3 Bucket Setup

### Required Permissions

Your AWS IAM user/role needs these S3 permissions:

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

### Bucket Structure

```
your-bucket-name/
├── session_images/
│   ├── {session_id}_bill.jpg
│   ├── {session_id}_9r.jpg
│   └── {session_id}_anugya.jpg
└── entry_pdfs/
    └── {entry_id}.pdf
```

## API Endpoints

### Generate PDF
```
POST /api/v1/weight-bridge/entries/{id}/generate_pdf/
Body: { "session_id": "uuid" }
```

### Download PDF
```
GET /api/v1/weight-bridge/entries/{id}/download_pdf/
```

**Local Response:**
```json
{
    "success": true,
    "file": "binary_pdf_data"
}
```

**S3 Response:**
```json
{
    "success": true,
    "download_url": "https://s3.amazonaws.com/...",
    "filename": "entry_id.pdf"
}
```

## Error Handling

The system handles various error scenarios:

1. **Missing AWS Credentials**: Falls back to local storage
2. **S3 Upload Failures**: Returns detailed error messages
3. **Network Issues**: Graceful degradation
4. **File Not Found**: Proper 404 responses

## Security Considerations

1. **Presigned URLs**: S3 downloads use temporary URLs (1-hour expiry)
2. **Content Types**: Proper MIME types set for all uploads
3. **Access Control**: IAM policies control bucket access
4. **Cleanup**: Temporary files are automatically removed

## Migration Guide

### From Local to S3

1. **Set up S3 bucket** with proper permissions
2. **Update environment variables**:
   ```bash
   USE_S3_STORAGE=True
   AWS_ACCESS_KEY_ID=your_key
   AWS_SECRET_ACCESS_KEY=your_secret
   AWS_STORAGE_BUCKET_NAME=your_bucket
   ```
3. **Restart application**
4. **New uploads** will go to S3
5. **Existing files** remain in local storage

### From S3 to Local

1. **Update environment variables**:
   ```bash
   USE_S3_STORAGE=False
   ```
2. **Restart application**
3. **New uploads** will go to local storage
4. **Existing S3 files** remain in S3

## Monitoring and Logging

The system logs all storage operations:

```python
logger.info(f"Image saved to S3: {s3_key}")
logger.info(f"PDF created and uploaded to S3: {s3_key}")
logger.error(f"Error saving image: {str(e)}")
```

## Cost Optimization

### S3 Lifecycle Policies

Consider setting up S3 lifecycle policies:

1. **Move to IA after 30 days**
2. **Move to Glacier after 90 days**
3. **Delete after 1 year**

### Example Lifecycle Policy

```json
{
    "Rules": [
        {
            "ID": "MoveToIA",
            "Status": "Enabled",
            "Transitions": [
                {
                    "Days": 30,
                    "StorageClass": "STANDARD_IA"
                }
            ]
        },
        {
            "ID": "MoveToGlacier",
            "Status": "Enabled",
            "Transitions": [
                {
                    "Days": 90,
                    "StorageClass": "GLACIER"
                }
            ]
        }
    ]
}
```

## Testing

### Local Testing
```bash
USE_S3_STORAGE=False
# Test with local files
```

### S3 Testing
```bash
USE_S3_STORAGE=True
AWS_ACCESS_KEY_ID=test_key
AWS_SECRET_ACCESS_KEY=test_secret
AWS_STORAGE_BUCKET_NAME=test-bucket
# Test with S3 uploads
```

## Troubleshooting

### Common Issues

1. **"NoCredentialsError"**: Check AWS credentials
2. **"AccessDenied"**: Verify IAM permissions
3. **"NoSuchBucket"**: Check bucket name and region
4. **"InvalidAccessKeyId"**: Verify access key format

### Debug Mode

Enable debug logging in Django settings:

```python
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
    },
    'loggers': {
        'apps.core.storage': {
            'handlers': ['console'],
            'level': 'DEBUG',
        },
    },
}
```
