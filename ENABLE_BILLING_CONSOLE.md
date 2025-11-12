# Enable Billing via Google Cloud Console

Since you're already authenticated in your browser, the easiest way to enable billing is through the Google Cloud Console.

## Quick Steps

### Option 1: Direct Link (Easiest)

1. **Click this link to open the billing setup page:**
   https://console.cloud.google.com/billing/linkedaccount?project=gen-lang-client-0436247108

2. **If you have a billing account:**
   - Select it from the dropdown
   - Click "Set account"

3. **If you don't have a billing account:**
   - Click "Create Account" or "Manage billing accounts"
   - Follow the prompts to create one
   - Then link it to your project

### Option 2: Manual Navigation

1. Go to: https://console.cloud.google.com
2. Select your project: `gen-lang-client-0436247108`
3. Navigate to: **Billing** → **Link a billing account**
4. Select or create a billing account
5. Click **Set account**

## Verify Billing is Enabled

After enabling billing, you can verify it's working by:

1. **In the Console:**
   - Go to: https://console.cloud.google.com/billing/linkedaccount?project=gen-lang-client-0436247108
   - You should see your billing account linked

2. **Via Command Line (after re-authenticating):**
   ```bash
   gcloud billing projects describe gen-lang-client-0436247108
   ```

## After Enabling Billing

Once billing is enabled, your Vertex AI Gemini service should work. Make sure your `.env` file has:

```env
GOOGLE_CLOUD_PROJECT_ID=gen-lang-client-0436247108
GOOGLE_CLOUD_LOCATION=us-central1
```

## If You Need to Re-authenticate CLI

If you want to use the CLI later, run:

```bash
gcloud auth login
gcloud auth application-default login
```

Then you can use commands like:
```bash
gcloud billing accounts list
gcloud billing projects link gen-lang-client-0436247108 --billing-account=BILLING_ACCOUNT_ID
```



