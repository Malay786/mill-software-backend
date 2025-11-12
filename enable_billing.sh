#!/bin/bash

# Enable Billing for Google Cloud Project
# This script helps link a billing account to your Google Cloud project

set -e

echo "========================================="
echo "Enable Billing for Google Cloud Project"
echo "========================================="
echo ""

# Get current project
PROJECT_ID=$(gcloud config get-value project 2>/dev/null || echo "")

if [ -z "$PROJECT_ID" ]; then
    echo "❌ Error: No project configured"
    echo "Please set your project first:"
    echo "  gcloud config set project YOUR_PROJECT_ID"
    exit 1
fi

echo "Current project: $PROJECT_ID"
echo ""

# Check if billing is already enabled
echo "Checking billing status..."
BILLING_ACCOUNT=$(gcloud billing projects describe "$PROJECT_ID" --format="value(billingAccountName)" 2>/dev/null || echo "")

if [ -n "$BILLING_ACCOUNT" ] && [ "$BILLING_ACCOUNT" != "" ]; then
    echo "✅ Billing is already enabled!"
    echo "Billing account: $BILLING_ACCOUNT"
    exit 0
fi

echo "Billing is not enabled for this project."
echo ""

# List available billing accounts
echo "Fetching available billing accounts..."
BILLING_ACCOUNTS=$(gcloud billing accounts list --format="table(name,displayName,open)" 2>&1)

if echo "$BILLING_ACCOUNTS" | grep -q "ERROR"; then
    echo "❌ Error accessing billing accounts. Please ensure you're authenticated:"
    echo "  gcloud auth login"
    echo ""
    echo "If you need to create a billing account, visit:"
    echo "  https://console.cloud.google.com/billing"
    exit 1
fi

echo "$BILLING_ACCOUNTS"
echo ""

# Prompt for billing account ID
echo "To enable billing, you need a billing account ID."
echo "The billing account ID is the part after 'billingAccounts/'"
echo "Example: If the name is 'billingAccounts/01ABCD-2EFGH3-4IJKL5', use '01ABCD-2EFGH3-4IJKL5'"
echo ""
read -p "Enter your billing account ID (or press Enter to open console): " billing_id

if [ -z "$billing_id" ]; then
    echo ""
    echo "Opening Google Cloud Console to enable billing..."
    echo "Visit: https://console.cloud.google.com/billing/linkedaccount?project=$PROJECT_ID"
    echo ""
    echo "Or run this command manually:"
    echo "  gcloud billing projects link $PROJECT_ID --billing-account=BILLING_ACCOUNT_ID"
    exit 0
fi

# Link billing account to project
echo ""
echo "Linking billing account to project..."
if gcloud billing projects link "$PROJECT_ID" --billing-account="$billing_id"; then
    echo ""
    echo "✅ Billing enabled successfully!"
    echo ""
    echo "Verifying billing status..."
    gcloud billing projects describe "$PROJECT_ID" --format="table(billingAccountName,billingEnabled)"
else
    echo ""
    echo "❌ Failed to link billing account"
    echo "Please check:"
    echo "1. The billing account ID is correct"
    echo "2. You have permission to link billing accounts"
    echo "3. The billing account is active"
    exit 1
fi

echo ""
echo "========================================="
echo "Billing Setup Complete!"
echo "========================================="
echo ""
echo "Your project '$PROJECT_ID' now has billing enabled."
echo "You can now use Vertex AI (Gemini API) services."
echo ""



