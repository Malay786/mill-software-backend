#!/bin/bash

# Google Cloud CLI Setup Script for Mill Software
# This script helps set up Google Cloud CLI authentication

set -e

echo "========================================="
echo "Google Cloud CLI Setup for Mill Software"
echo "========================================="
echo ""

# Check if gcloud is installed
if ! command -v gcloud &> /dev/null; then
    echo "❌ Error: gcloud is not installed"
    echo "Please install Google Cloud SDK first:"
    echo "  https://cloud.google.com/sdk/docs/install"
    exit 1
fi

echo "✅ gcloud is installed"
echo ""

# Step 1: Authenticate
echo "Step 1: Authenticating with Google Cloud..."
echo "This will open a browser window for you to sign in."
read -p "Press Enter to continue..."
gcloud auth login

# Step 2: Show current project
echo ""
echo "Step 2: Current project configuration"
CURRENT_PROJECT=$(gcloud config get-value project 2>/dev/null || echo "Not set")
echo "Current project: $CURRENT_PROJECT"
echo ""

# Step 3: Ask if user wants to change project
read -p "Do you want to set a different project? (y/n): " change_project
if [ "$change_project" = "y" ]; then
    read -p "Enter your Google Cloud Project ID: " project_id
    gcloud config set project "$project_id"
    echo "✅ Project set to: $project_id"
else
    echo "Using current project: $CURRENT_PROJECT"
fi

# Step 4: Set up Application Default Credentials
echo ""
echo "Step 3: Setting up Application Default Credentials..."
echo "This is required for your Python code to authenticate automatically."
read -p "Press Enter to continue..."
gcloud auth application-default login

# Step 5: Enable required APIs
echo ""
echo "Step 4: Enabling required Google Cloud APIs..."
PROJECT_ID=$(gcloud config get-value project)

echo "Enabling Vertex AI API..."
gcloud services enable aiplatform.googleapis.com --project="$PROJECT_ID"

echo "Enabling Cloud Storage API (if needed)..."
gcloud services enable storage-api.googleapis.com --project="$PROJECT_ID"

echo ""
echo "✅ APIs enabled successfully"
echo ""

# Step 6: Verify setup
echo "Step 5: Verifying setup..."
echo ""
echo "Authenticated accounts:"
gcloud auth list
echo ""
echo "Current project:"
gcloud config get-value project
echo ""
echo "Testing Application Default Credentials..."
if gcloud auth application-default print-access-token &> /dev/null; then
    echo "✅ Application Default Credentials are working"
else
    echo "❌ Application Default Credentials not set up correctly"
fi

echo ""
echo "========================================="
echo "Setup Complete!"
echo "========================================="
echo ""
echo "Next steps:"
echo "1. Update your .env file with:"
echo "   GOOGLE_CLOUD_PROJECT_ID=$(gcloud config get-value project)"
echo "   GOOGLE_CLOUD_LOCATION=us-central1"
echo ""
echo "2. Test your setup by running your Django application"
echo ""



