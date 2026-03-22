# OAuth Setup Guide for BidCraft

## Quick Fix (5 minutes)

### Step 1: Add env var to .env.production
```
NEXT_PUBLIC_AUTH_PROVIDERS=google,github
```

### Step 2: Configure Google OAuth in Supabase
1. Go to https://supabase.com/dashboard → BidCraft project → Authentication → Providers
2. Enable **Google**
3. Go to https://console.cloud.google.com → Create OAuth 2.0 credentials
   - Application type: Web application
   - Authorized redirect URI: `https://wiabsinaaidthbdtxief.supabase.co/auth/v1/callback`
4. Copy Client ID and Client Secret into Supabase Google provider settings
5. Save

### Step 3: Configure GitHub OAuth in Supabase
1. Same Supabase dashboard → Authentication → Providers → Enable **GitHub**
2. Go to https://github.com/settings/developers → New OAuth App
   - Homepage URL: `https://buildbid.app`
   - Authorization callback URL: `https://wiabsinaaidthbdtxief.supabase.co/auth/v1/callback`
3. Copy Client ID and Client Secret into Supabase GitHub provider settings
4. Save

### Step 4: Redeploy
- Railway: Needs manual redeploy from dashboard
- Vercel/buildbid.app: Should auto-deploy from git push

## Notes
- The login page at `/login` already handles OAuth — it reads `NEXT_PUBLIC_AUTH_PROVIDERS` and shows buttons
- After OAuth sign-in, users redirect to `/dashboard`
- Supabase project URL: `https://wiabsinaaidthbdtxief.supabase.co`
