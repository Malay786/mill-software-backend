# Google Cloud CLI Setup Guide

This guide will help you set up Google Cloud CLI (gcloud) for your Mill Software project.

## Prerequisites

- Google Cloud CLI (gcloud) is already installed
- A Google Cloud account with a project

## Step 1: Authenticate with Google Cloud

Run the following command in your terminal:

```bash
gcloud auth login
```

This will open a browser window. Sign in with your Google account and grant the necessary permissions.

## Step 2: Set Your Project

After authentication, set your Google Cloud project:

```bash
gcloud config set project YOUR_PROJECT_ID
```

Replace `YOUR_PROJECT_ID` with your actual Google Cloud project ID.

**Note:** Your current project is set to: `gen-lang-client-0436247108`

If this is correct, you can skip this step. Otherwise, update it with the command above.

## Step 3: Set Up Application Default Credentials (ADC)

Application Default Credentials allow your Python code to authenticate automatically. Run:

```bash
gcloud auth application-default login
```

This will also open a browser for authentication. This is required for the Vertex AI Gemini service to work.

## Step 4: Verify Setup

Verify your authentication:

```bash
# Check authenticated accounts
gcloud auth list

# Check current project
gcloud config get-value project

# Test application default credentials
gcloud auth application-default print-access-token
```

## Step 5: Configure Environment Variables

Update your `.env` file in the backend root with:

```env
# Google Cloud Vertex AI Configuration
GOOGLE_CLOUD_PROJECT_ID=your-project-id
GOOGLE_CLOUD_LOCATION=us-central1

# Optional: If using service account key file instead of ADC
# GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account-key.json
```

## Step 6: Enable Required APIs

Make sure the following APIs are enabled in your Google Cloud project:

```bash
# Enable Vertex AI API
gcloud services enable aiplatform.googleapis.com

# Enable Cloud Storage API (if using S3 alternative)
gcloud services enable storage-api.googleapis.com
```

## Alternative: Using Service Account (Recommended for Production)

For production environments, it's better to use a service account:

### 1. Create a Service Account

```bash
gcloud iam service-accounts create mill-software-sa \
    --display-name="Mill Software Service Account"
```

### 2. Grant Required Permissions

```bash
# Get your project ID
PROJECT_ID=$(gcloud config get-value project)

# Grant Vertex AI User role
gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:mill-software-sa@$PROJECT_ID.iam.gserviceaccount.com" \
    --role="roles/aiplatform.user"

# Grant Storage Object Admin (if needed)
gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:mill-software-sa@$PROJECT_ID.iam.gserviceaccount.com" \
    --role="roles/storage.objectAdmin"
```

### 3. Create and Download Key

```bash
# Create key file
gcloud iam service-accounts keys create ~/mill-software-key.json \
    --iam-account=mill-software-sa@$PROJECT_ID.iam.gserviceaccount.com

# Set environment variable
export GOOGLE_APPLICATION_CREDENTIALS=~/mill-software-key.json
```

### 4. Update .env File

```env
GOOGLE_APPLICATION_CREDENTIALS=/home/user/mill-software-key.json
```

## Troubleshooting

### Issue: "Permission denied" errors

**Solution:** Make sure you have the correct IAM roles:
- `roles/aiplatform.user` for Vertex AI
- `roles/storage.objectAdmin` for Cloud Storage (if used)

### Issue: "Project not found"

**Solution:** Verify your project ID:
```bash
gcloud projects list
gcloud config set project YOUR_PROJECT_ID
```

### Issue: "API not enabled"

**Solution:** Enable the required APIs:
```bash
gcloud services enable aiplatform.googleapis.com
```

### Issue: Application Default Credentials not found

**Solution:** Re-run:
```bash
gcloud auth application-default login
```

## Testing the Setup

After setup, test your configuration:

```python
# Test script (test_gcloud.py)
from google.cloud import aiplatform
import vertexai
from vertexai.preview.generative_models import GenerativeModel

# Initialize Vertex AI
PROJECT_ID = "your-project-id"
LOCATION = "us-central1"

vertexai.init(project=PROJECT_ID, location=LOCATION)
model = GenerativeModel('gemini-2.5-pro')

print("✅ Google Cloud setup is working!")
```

Run it:
```bash
cd mill-software-backend
python test_gcloud.py
```

## Next Steps

1. Complete the authentication steps above
2. Update your `.env` file with the correct project ID
3. Test the OCR processing service
4. For production, consider using a service account



