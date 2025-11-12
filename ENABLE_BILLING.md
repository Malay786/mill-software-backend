# Enable Billing for Google Cloud Project

Vertex AI (Google's Gemini API) requires billing to be enabled on your Google Cloud project.

## Quick Setup

### Option 1: Using the Script (Recommended)

```bash
cd /home/user/Desktop/Mill\ Software/mill-software-backend
./enable_billing.sh
```

The script will:
- Check your current project
- List available billing accounts
- Link a billing account to your project
- Verify the setup

### Option 2: Manual Setup via Command Line

1. **List your billing accounts:**
```bash
gcloud billing accounts list
```

2. **Link billing account to your project:**
```bash
# Replace BILLING_ACCOUNT_ID with your actual billing account ID
gcloud billing projects link gen-lang-client-0436247108 --billing-account=BILLING_ACCOUNT_ID
```

The billing account ID is the part after `billingAccounts/` in the account name.
Example: If the name is `billingAccounts/01ABCD-2EFGH3-4IJKL5`, use `01ABCD-2EFGH3-4IJKL5`

3. **Verify billing is enabled:**
```bash
gcloud billing projects describe gen-lang-client-0436247108
```

### Option 3: Using Google Cloud Console

1. Open the [Google Cloud Console](https://console.cloud.google.com)
2. Navigate to **Billing** → **Link a billing account**
3. Select your project: `gen-lang-client-0436247108`
4. Choose or create a billing account
5. Click **Set account**

Direct link: https://console.cloud.google.com/billing/linkedaccount?project=gen-lang-client-0436247108

## Create a Billing Account (If Needed)

If you don't have a billing account yet:

1. Visit: https://console.cloud.google.com/billing
2. Click **Create Account**
3. Follow the prompts to set up billing
4. Then link it to your project using one of the methods above

## Verify Billing Status

Check if billing is enabled:

```bash
# Check billing status
gcloud billing projects describe gen-lang-client-0436247108

# Or check via API
gcloud billing projects describe gen-lang-client-0436247108 --format="table(billingAccountName,billingEnabled)"
```

## Troubleshooting

### Error: "You do not currently have an active account selected"

**Solution:** Authenticate with gcloud:
```bash
gcloud auth login
```

### Error: "Permission denied"

**Solution:** You need the `Billing Account User` or `Billing Account Administrator` role. Contact your organization's billing administrator.

### Error: "Billing account not found"

**Solution:** 
- Verify the billing account ID is correct
- Ensure the billing account exists and is active
- Check that you have access to the billing account

### Error: "Project not found"

**Solution:** Verify your project ID:
```bash
gcloud config get-value project
gcloud projects list
```

## Important Notes

- **Free Tier:** Google Cloud offers a free tier with $300 credit for new accounts
- **Vertex AI Pricing:** Check [Vertex AI pricing](https://cloud.google.com/vertex-ai/pricing) for current rates
- **Billing Alerts:** Set up billing alerts in the console to monitor usage

## After Enabling Billing

Once billing is enabled, your Vertex AI Gemini service should work. Test it by:

1. Ensuring your `.env` file has the correct project ID:
```env
GOOGLE_CLOUD_PROJECT_ID=gen-lang-client-0436247108
GOOGLE_CLOUD_LOCATION=us-central1
```

2. Running your Django application and testing the OCR service

## Next Steps

1. ✅ Enable billing (you are here)
2. Ensure Application Default Credentials are set up:
   ```bash
   gcloud auth application-default login
   ```
3. Test your OCR processing service



