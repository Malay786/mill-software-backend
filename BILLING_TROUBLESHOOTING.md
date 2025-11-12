# Billing Troubleshooting Guide

You're still getting a billing error even though billing appears to be enabled. Here's how to resolve it:

## Quick Fix: Verify Billing in Console

**Direct Link to Enable/Verify Billing:**
https://console.developers.google.com/billing/enable?project=gen-lang-client-0436247108

**Or use the Google Cloud Console:**
https://console.cloud.google.com/billing/linkedaccount?project=gen-lang-client-0436247108

## Common Issues and Solutions

### Issue 1: Billing Account Not Active

Even if billing is linked, the billing account itself might not be active.

**Solution:**
1. Go to: https://console.cloud.google.com/billing
2. Check if your billing account shows as "Active"
3. If it shows "Closed" or "Suspended", you need to reactivate it
4. Make sure your payment method is valid

### Issue 2: Propagation Delay

Billing changes can take 5-15 minutes to propagate.

**Solution:**
- Wait 10-15 minutes after enabling billing
- Try your request again
- If still not working, try disconnecting and reconnecting the billing account

### Issue 3: Wrong Project Selected

Make sure you're working with the correct project.

**Verify:**
```bash
gcloud config get-value project
# Should show: gen-lang-client-0436247108
```

### Issue 4: Billing Account Permissions

Your account might not have permission to use the billing account.

**Solution:**
1. Go to: https://console.cloud.google.com/billing
2. Select your billing account
3. Go to "Account Management" → "Account Members"
4. Ensure your account (malaydewari@gmail.com) has "Billing Account User" or "Billing Account Administrator" role

### Issue 5: API Not Enabled with Billing

The API might be enabled but not properly linked to billing.

**Solution:**
1. Go to: https://console.cloud.google.com/apis/library/aiplatform.googleapis.com?project=gen-lang-client-0436247108
2. Make sure the API shows as "Enabled"
3. If there's a billing warning, click on it and follow the prompts

## Step-by-Step Fix

### Step 1: Verify Billing Account Status

1. Visit: https://console.cloud.google.com/billing
2. Check that your billing account (01380F-E89463-844FE4) shows as "Active"
3. Verify your payment method is valid

### Step 2: Verify Project Billing Link

1. Visit: https://console.cloud.google.com/billing/linkedaccount?project=gen-lang-client-0436247108
2. Confirm the billing account is linked
3. If not linked, click "Link a billing account" and select your account

### Step 3: Refresh the Link (If Needed)

If billing is linked but still not working:

1. Go to: https://console.cloud.google.com/billing/linkedaccount?project=gen-lang-client-0436247108
2. Click "Change billing account"
3. Select the same billing account again (this forces a refresh)
4. Wait 5-10 minutes

### Step 4: Verify API Status

1. Visit: https://console.cloud.google.com/apis/library/aiplatform.googleapis.com?project=gen-lang-client-0436247108
2. Ensure it shows "API enabled"
3. If there are any warnings about billing, address them

### Step 5: Test Again

After completing the above steps, wait 5-10 minutes and try your OCR request again.

## Alternative: Use Service Account

If the issue persists, you might need to use a service account with explicit permissions:

1. Create a service account in the project
2. Grant it "Vertex AI User" role
3. Download the service account key
4. Set `GOOGLE_APPLICATION_CREDENTIALS` in your `.env` file

## Still Not Working?

If none of the above works:

1. **Check Billing Account Status:**
   - Visit: https://console.cloud.google.com/billing
   - Ensure the account is active and has a valid payment method

2. **Contact Google Cloud Support:**
   - If billing is definitely enabled and active, there might be a backend issue
   - Contact support through: https://cloud.google.com/support

3. **Try a Different Billing Account:**
   - If you have access to another billing account, try linking that one
   - Sometimes accounts can have restrictions

## Verification Commands

Run these commands to verify everything:

```bash
# Check billing status
gcloud billing projects describe gen-lang-client-0436247108

# Check API status
gcloud services list --enabled --filter="name:aiplatform.googleapis.com"

# Check authentication
gcloud auth list
gcloud auth application-default print-access-token
```



