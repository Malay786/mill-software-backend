#!/bin/bash

# Check Billing Status for Google Cloud Project
# This script verifies billing is properly configured

set -e

PROJECT_ID="gen-lang-client-0436247108"

echo "========================================="
echo "Checking Billing Status"
echo "========================================="
echo ""

echo "Project: $PROJECT_ID"
echo ""

# Check billing status
echo "1. Checking billing status..."
BILLING_STATUS=$(gcloud billing projects describe "$PROJECT_ID" --format="json" 2>&1)

if echo "$BILLING_STATUS" | grep -q "billingEnabled.*true"; then
    echo "✅ Billing is ENABLED"
    BILLING_ACCOUNT=$(echo "$BILLING_STATUS" | grep -o '"billingAccountName": "[^"]*"' | cut -d'"' -f4)
    echo "   Billing Account: $BILLING_ACCOUNT"
else
    echo "❌ Billing is NOT enabled"
    exit 1
fi

echo ""

# Check if Vertex AI API is enabled
echo "2. Checking Vertex AI API status..."
API_STATUS=$(gcloud services list --enabled --filter="name:aiplatform.googleapis.com" --format="value(state)" --project="$PROJECT_ID" 2>&1)

if [ "$API_STATUS" = "ENABLED" ]; then
    echo "✅ Vertex AI API is ENABLED"
else
    echo "❌ Vertex AI API is NOT enabled"
    echo "   Enabling now..."
    gcloud services enable aiplatform.googleapis.com --project="$PROJECT_ID"
fi

echo ""

# Check Application Default Credentials
echo "3. Checking Application Default Credentials..."
if gcloud auth application-default print-access-token > /dev/null 2>&1; then
    echo "✅ Application Default Credentials are configured"
else
    echo "❌ Application Default Credentials are NOT configured"
    echo "   Run: gcloud auth application-default login"
fi

echo ""

# Summary
echo "========================================="
echo "Summary"
echo "========================================="
echo ""
echo "If billing was just enabled, it may take 5-10 minutes to propagate."
echo ""
echo "If you're still getting billing errors after waiting:"
echo "1. Verify billing account is active:"
echo "   Visit: https://console.cloud.google.com/billing"
echo ""
echo "2. Check project billing link:"
echo "   Visit: https://console.cloud.google.com/billing/linkedaccount?project=$PROJECT_ID"
echo ""
echo "3. Try refreshing the billing link:"
echo "   gcloud billing projects link $PROJECT_ID --billing-account=01380F-E89463-844FE4"
echo ""



