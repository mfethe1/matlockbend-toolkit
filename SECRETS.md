# SECRETS.md - Credential Inventory (Locations & Status)

**This file is a credential INVENTORY, not a credential store.**
No plaintext secrets are stored here. Each entry references where the credential is stored and its rotation status.

---

## Anthropic API (2026-02-19)
- **API Key:** Stored in env var `ANTHROPIC_API_KEY`
- **Rotation status:** NEEDS ROTATION -- key was exposed in git (flagged 2026-02-27)
- **Last rotated:** never
- **Funds:** $45 remaining (verified 2026-02-19)

## Schwab API (2026-02-18)
- **App Key:** Stored in `~/.openclaw/trading.env`
- **App Secret:** Stored in `~/.openclaw/trading.env`
- **Redirect URI:** `https://127.0.0.1`
- **Rotation status:** NEEDS ROTATION -- keys were exposed in git (flagged 2026-02-27)
- **Last rotated:** never
- **Notes:** Recovered from session logs. Plaintext redacted from this file 2026-02-27.

## Twilio (2026-02-13)
- **Account SID:** Stored in `~/.openclaw/secrets/twilio.env` as `TWILIO_ACCOUNT_SID`
- **Auth Token:** Stored in `~/.openclaw/secrets/twilio.env` as `TWILIO_AUTH_TOKEN`
- **API Key SID:** Stored in `~/.openclaw/secrets/twilio.env` as `TWILIO_API_KEY_SID`
- **API Key Secret:** Stored in `~/.openclaw/secrets/twilio.env` as `TWILIO_API_KEY_SECRET`
- **Phone Number:** `+13152734843`
- **Rotation status:** NEEDS ROTATION -- was previously stored in plaintext in this file
- **Last rotated:** never

## Cloudflare -- Personal (Mfethe1@gmail.com)
- **Account ID:** Stored in `~/.openclaw/secrets/cloudflare.env` as `CF_PERSONAL_ACCOUNT_ID`
- **DNS Token:** Stored in `~/.openclaw/secrets/cloudflare.env` as `CF_PERSONAL_DNS_TOKEN`
- **Pages Token (old):** Stored in `~/.openclaw/secrets/cloudflare.env` as `CF_PERSONAL_PAGES_TOKEN_OLD`
- **Token Creator Token:** Stored in `~/.openclaw/secrets/cloudflare.env` as `CF_PERSONAL_CREATOR_TOKEN`
- **IssueFlow Pages Deploy Token:** Stored in `~/.openclaw/secrets/cloudflare.env` as `CF_ISSUEFLOW_DEPLOY_TOKEN`
- **fermware.io Zone ID:** Stored in `~/.openclaw/secrets/cloudflare.env` as `CF_FERMWARE_ZONE_ID`
- **IssueFlow Pages Project:** `issueflow-ai` (https://issueflow-ai.pages.dev)
- **Rotation status:** NEEDS ROTATION -- was previously stored in plaintext in this file
- **Last rotated:** never

## Cloudflare -- Protelynx
- **Account ID:** Stored in `~/.openclaw/secrets/cloudflare.env` as `CF_PROTELYNX_ACCOUNT_ID`
- **fermware.io Zone ID (old):** Stored in `~/.openclaw/secrets/cloudflare.env` as `CF_PROTELYNX_FERMWARE_ZONE_ID`
- **Rotation status:** NEEDS ROTATION -- was previously stored in plaintext in this file
- **Last rotated:** never

## Cloudflare (User Provided 2026-02-18)
- **Token:** Stored in `~/.openclaw/secrets/cloudflare.env` as `CF_USER_TOKEN_20260218`
- **Rotation status:** EXPIRED / USELESS -- valid but empty scope (cannot see zones)
- **Last rotated:** never

## Cloudflare (Macklemore-DNS-Edit, Generated 2026-02-18)
- **Token:** Stored in `~/.openclaw/secrets/cloudflare.env` as `CF_MACKLEMORE_DNS_TOKEN`
- **Name:** Macklemore-DNS-Edit
- **Scope:** buildbid.app (DNS Write)
- **Rotation status:** NEEDS ROTATION -- was previously stored in plaintext in this file
- **Last rotated:** never

## Jira / Atlassian
- **Client ID:** Stored in `~/.openclaw/secrets/jira.env` as `JIRA_CLIENT_ID`
- **Client Secret:** Stored in `~/.openclaw/secrets/jira.env` as `JIRA_CLIENT_SECRET`
- **Rotation status:** NEEDS ROTATION -- was previously stored in plaintext in this file
- **Last rotated:** never

## Cal.com
- **API Key:** Stored in `~/.openclaw/secrets/calcom.env` as `CALCOM_API_KEY`
- **Use:** Scheduling for Protelynx sales calls
- **Rotation status:** NEEDS ROTATION -- was previously stored in plaintext in this file
- **Last rotated:** never

## Stripe -- LIVE (Production)
- **Secret Key:** Stored in `~/.openclaw/secrets/stripe.env` as `STRIPE_LIVE_SECRET_KEY`
- **Restricted Key:** Stored in `~/.openclaw/secrets/stripe.env` as `STRIPE_LIVE_RESTRICTED_KEY`
- **Publishable Key:** Stored in `~/.openclaw/secrets/stripe.env` as `STRIPE_LIVE_PUBLISHABLE_KEY`
- **Webhook Secret:** Stored in `~/.openclaw/secrets/stripe.env` as `STRIPE_LIVE_WEBHOOK_SECRET`
- **Webhook URL:** `https://api-production-86f5.up.railway.app/api/v1/webhooks/stripe`
- **Products:**
  - Starter Monthly ($99): `price_1SzUIpIJtPnKd4mQPgxPpfbs`
  - Starter Annual ($990): `price_1SzUIpIJtPnKd4mQkaD3Txko`
  - Pro Monthly ($199): `price_1SzUIqIJtPnKd4mQxKBb0SL3`
  - Pro Annual ($1990): `price_1SzUIqIJtPnKd4mQ0fJalxZK`
- **Rotation status:** NEEDS ROTATION -- was previously stored in plaintext in this file
- **Last rotated:** never

## Stripe -- TEST (Staging)
- **Publishable Key:** Stored in `~/.openclaw/secrets/stripe.env` as `STRIPE_TEST_PUBLISHABLE_KEY`
- **Restricted Key:** Stored in `~/.openclaw/secrets/stripe.env` as `STRIPE_TEST_RESTRICTED_KEY`
- **Webhook Secret:** Stored in `~/.openclaw/secrets/stripe.env` as `STRIPE_TEST_WEBHOOK_SECRET`
- **Webhook URL:** `https://api-staging-5871.up.railway.app/api/v1/webhooks/stripe`
- **Rotation status:** NEEDS ROTATION -- was previously stored in plaintext in this file
- **Last rotated:** never

## Google Ads API (2026-02-15)
- **Client ID:** `500451770787-9v2mg98r0baj3v8vgsfrgpjsqfb7qk05.apps.googleusercontent.com` (non-secret identifier)
- **Client Secret:** Stored in `~/.openclaw/secrets/google-ads.env` as `GOOGLE_ADS_CLIENT_SECRET`
- **Developer Token:** Stored in `~/.openclaw/secrets/google-ads.env` as `GOOGLE_ADS_DEVELOPER_TOKEN`
- **Customer ID:** `442-069-3646` (non-secret identifier)
- **Refresh Token:** Stored in `~/.openclaw/secrets/google-ads.env` as `GOOGLE_ADS_REFRESH_TOKEN`
- **Mode:** Test (not yet approved for production)
- **Rotation status:** NEEDS ROTATION -- was previously stored in plaintext in this file
- **Last rotated:** never

## X/Twitter API (2026-02-15)
- **Bearer Token:** Stored in `~/.openclaw/secrets/twitter.env` as `TWITTER_BEARER_TOKEN`
- **API Key:** Stored in `~/.openclaw/secrets/twitter.env` as `TWITTER_API_KEY`
- **API Secret:** Stored in `~/.openclaw/secrets/twitter.env` as `TWITTER_API_SECRET`
- **Access Token:** Stored in `~/.openclaw/secrets/twitter.env` as `TWITTER_ACCESS_TOKEN`
- **Access Token Secret:** Stored in `~/.openclaw/secrets/twitter.env` as `TWITTER_ACCESS_TOKEN_SECRET`
- **OAuth 1.0 Consumer Key:** Stored in `~/.openclaw/secrets/twitter.env` as `TWITTER_OAUTH1_CONSUMER_KEY`
- **OAuth 1.0 Consumer Secret:** Stored in `~/.openclaw/secrets/twitter.env` as `TWITTER_OAUTH1_CONSUMER_SECRET`
- **OAuth 2.0 Client ID:** Stored in `~/.openclaw/secrets/twitter.env` as `TWITTER_OAUTH2_CLIENT_ID`
- **OAuth 2.0 Client Secret:** Stored in `~/.openclaw/secrets/twitter.env` as `TWITTER_OAUTH2_CLIENT_SECRET`
- **OAuth 2.0 Access Token:** Stored in `~/.openclaw/secrets/twitter.env` as `TWITTER_OAUTH2_ACCESS_TOKEN`
- **OAuth 2.0 Refresh Token:** Stored in `~/.openclaw/secrets/twitter.env` as `TWITTER_OAUTH2_REFRESH_TOKEN`
- **Token Expires:** 7200s (use refresh token to renew)
- **Scopes:** tweet.write, tweet.read, users.read, offline.access
- **Rotation status:** NEEDS ROTATION -- was previously stored in plaintext in this file
- **Last rotated:** never

## YouTube Analytics
- **API Key:** Stored in `~/.openclaw/secrets/youtube.env` as `YOUTUBE_API_KEY`
- **Rotation status:** NEEDS ROTATION -- was previously stored in plaintext in this file
- **Last rotated:** never

## AudioPod AI
- **API Key:** Stored in `~/.openclaw/secrets/audiopod.env` as `AUDIOPOD_API_KEY`
- **Rotation status:** NEEDS ROTATION -- was previously stored in plaintext in this file
- **Last rotated:** never

## UnusualWhales
- **API Key:** Stored in `~/.openclaw/secrets/unusualwhales.env` as `UNUSUALWHALES_API_KEY`
- **Base URL:** `https://api.unusualwhales.com/api`
- **Auth:** `Authorization: Bearer {key}`
- **Working Endpoint:** `/option-trades/flow-alerts`
- **Rotation status:** NEEDS ROTATION -- was previously stored in plaintext in this file
- **Last rotated:** never

## Massive.com (formerly Polygon.io)
- **API Key (Options Advanced):** Stored in `~/.openclaw/secrets/massive.env` as `MASSIVE_API_KEY_OPTIONS`
- **API Key (v3):** Stored in `~/.openclaw/secrets/massive.env` as `MASSIVE_API_KEY_V3`
- **Base URL:** `https://api.massive.com`
- **Rotation status:** NEEDS ROTATION -- was previously stored in plaintext in this file
- **Last rotated:** never

## ORATS
- **API Key:** Stored in `~/.openclaw/secrets/orats.env` as `ORATS_API_KEY`
- **Base URL:** `https://api.orats.io/datav2/`
- **Auth:** `?token={key}`
- **Rate Limit:** 100 req/min, 5000 rows max
- **Rotation status:** NEEDS ROTATION -- was previously stored in plaintext in this file
- **Last rotated:** never

## Firecrawl
- **API Key:** Stored in `~/.openclaw/secrets/firecrawl.env` as `FIRECRAWL_API_KEY`
- **Rotation status:** NEEDS ROTATION -- was previously stored in plaintext in this file
- **Last rotated:** never

## memU Shared Memory (2026-02-24)
- **API Key:** Stored in `~/.openclaw/secrets/memu.env` as `MEMU_API_KEY`
- **Base URL:** `https://api-production-86f5.up.railway.app/api/v1/memu`
- **Auth Header:** `X-MemU-Key: $MEMU_API_KEY`
- **Railway Project:** `issueflow-backend` (production, service: api)
- **Also set as:** `MEMU_SHARED_SECRET` in Railway environment variables
- **Rotation status:** NEEDS ROTATION -- was previously stored in plaintext in this file
- **Last rotated:** never

## Brave Search
- **API Key:** Stored in `~/.openclaw/secrets/brave.env` as `BRAVE_SEARCH_API_KEY`
- **Rotation status:** NEEDS ROTATION -- was previously stored in plaintext in this file
- **Last rotated:** never

## Supabase (BuildBid - 2026-02-18)
- **URL:** `https://wiabsinaaidthbdtxief.supabase.co` (non-secret endpoint)
- **Anon Key:** Stored in `~/.openclaw/secrets/supabase.env` as `SUPABASE_ANON_KEY`
- **Rotation status:** CURRENT -- anon key is a publishable/client-side key, low risk
- **Last rotated:** never

## Cloudflare R2 (BuildBid - 2026-02-23)
- **Endpoint:** `https://f5ed727392de923c7733b37190849bd2.r2.cloudflarestorage.com`
- **Bucket:** `buildbid-app`
- **Credentials:** Received via Telegram group; stored in `~/.openclaw/secrets/cloudflare-r2.env`
- **Rotation status:** NEEDS ROTATION -- credentials were shared via Telegram, treat as exposed. Rotate immediately after pipeline cutover.
- **Last rotated:** never

## Railway (2026-02-18)
- **Token:** Stored in `~/.openclaw/secrets/railway.env` as `RAILWAY_TOKEN`
- **SSH access:** Enabled
- **Rotation status:** NEEDS ROTATION -- was previously stored in plaintext in this file
- **Last rotated:** never

## Telegram Channel IDs
- **Coding Projects:** `-5198788775` (may be `-1005198788775` if supergroup)
- **Note:** Channel IDs are not secrets; kept here for reference.

## EDrive SMB Credentials
- **Host:** `192.168.4.92`
- **Share:** `EDrive`
- **Username:** Stored in `~/.openclaw/secrets/edrive.env` as `EDRIVE_SMB_USER`
- **Password:** Stored in `~/.openclaw/secrets/edrive.env` as `EDRIVE_SMB_PASSWORD`
- **Rotation status:** NEEDS ROTATION -- was previously stored in plaintext in this file (including password in connection string)
- **Last rotated:** never
