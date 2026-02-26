# JiraFlow OAuth 2.0 Setup Guide

## Google OAuth Configuration

### 1. Create OAuth 2.0 Client ID
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Select project or create new one
3. Navigate to **APIs & Services** → **Credentials**
4. Click **+ CREATE CREDENTIALS** → **OAuth client ID**
5. Application type: **Web application**
6. Name: `JiraFlow Staging`

### 2. Configure Authorized Redirect URIs
Add these redirect URIs:
```
https://frontend-staging-13a7.up.railway.app/auth/callback/google
https://api-staging-5871.up.railway.app/api/v1/auth/sso/google/callback
```

### 3. Get Credentials
After creating, note:
- **Client ID**: `GOOGLE_CLIENT_ID`
- **Client Secret**: `GOOGLE_CLIENT_SECRET`

### 4. Add to Railway
```bash
railway variables set \
  GOOGLE_CLIENT_ID="your-client-id" \
  GOOGLE_CLIENT_SECRET="your-client-secret" \
  --service api
```

### 5. Frontend Variable (if needed)
```bash
railway variables set \
  NEXT_PUBLIC_GOOGLE_CLIENT_ID="your-client-id" \
  --service frontend
```

## Microsoft / Azure AD OAuth Configuration

### 1. Register Application
1. Go to [Azure Portal](https://portal.azure.com/)
2. Navigate to **Microsoft Entra ID** (formerly Azure AD)
3. **App registrations** → **+ New registration**
4. Name: `JiraFlow Staging`
5. Supported account types: **Accounts in any organizational directory and personal Microsoft accounts**

### 2. Configure Redirect URIs
Platform: **Web**
```
https://frontend-staging-13a7.up.railway.app/auth/callback/microsoft
https://api-staging-5871.up.railway.app/api/v1/auth/sso/microsoft/callback
```

### 3. Create Client Secret
1. Go to **Certificates & secrets**
2. **+ New client secret**
3. Description: `JiraFlow Staging`
4. Expires: 24 months (or as needed)
5. Copy the **Value** (not the Secret ID)

### 4. Get Application Details
- **Application (client) ID**: `AZURE_CLIENT_ID`
- **Directory (tenant) ID**: `AZURE_TENANT_ID`
- **Client secret value**: `AZURE_CLIENT_SECRET`

### 5. Add to Railway
```bash
railway variables set \
  AZURE_TENANT_ID="your-tenant-id" \
  AZURE_CLIENT_ID="your-client-id" \
  AZURE_CLIENT_SECRET="your-client-secret" \
  --service api
```

## Testing OAuth Flow

### Google OAuth Test
```bash
# Direct browser to:
https://frontend-staging-13a7.up.railway.app/auth/sso/google

# Should redirect to Google consent screen, then back to app
```

### Microsoft OAuth Test
```bash
# Direct browser to:
https://frontend-staging-13a7.up.railway.app/auth/sso/microsoft

# Should redirect to Microsoft login, then back to app
```

## Status

- ✅ SSO infrastructure exists in codebase
- ✅ Frontend routes configured: `/app/(auth)/sso/[provider]/callback/`
- ✅ Backend expects env vars: `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `AZURE_*`
- ⏳ Credentials need to be created in GCP/Azure consoles
- ⏳ Credentials need to be added to Railway as environment variables

## Next Steps

1. Create OAuth apps in Google Cloud Console and Azure Portal
2. Inject credentials into Railway
3. Test end-to-end OAuth flows
4. Document any additional configuration needed
