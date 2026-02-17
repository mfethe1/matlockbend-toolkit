# TOOLS.md - Local Notes

Skills define _how_ tools work. This file is for _your_ specifics — the stuff that's unique to your setup.

## What Goes Here

Things like:

- Camera names and locations
- SSH hosts and aliases
- Preferred voices for TTS
- Speaker/room names
- Device nicknames
- Anything environment-specific

## Examples

```markdown
### Cameras

- living-room → Main area, 180° wide angle
- front-door → Entrance, motion-triggered

### SSH

- home-server → 192.168.1.100, user: admin

### TTS

- Preferred voice: "Nova" (warm, slightly British)
- Default speaker: Kitchen HomePod
```

## Why Separate?

Skills are shared. Your setup is yours. Keeping them apart means you can update skills without losing your notes, and share skills without leaking your infrastructure.

### JiraFlow API (Production)
- Base URL: https://api-production-86f5.up.railway.app
- API Key: jf_pPgeMffoYxd70r2gip6m_k0FmRb4Z119_-AREw_IuQA
- Auth Header: X-API-Key
- User: agents@protelynx.ai (org: Protelynx)
- Access Token (expires): stored in memory, regenerate via /api/v1/auth/login
- Refresh Token: stored in memory

### Google Ads API
- Client ID: 500451770787-9v2mg98r0baj3v8vgsfrgpjsqfb7qk05.apps.googleusercontent.com
- Client Secret: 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
- Developer Token: 73mNZhVaR1yoUpOLTEZe0Q
- Status: Test mode
- Gtag ID: AW-17716841198
- Customer ID: 442-069-3646
- Refresh Token: 1//01N8omPg1DCHOCgYIARAAGAESNwF-L9Ir1R-Ovw-qM_I-6-4VEjnQkUGYA-jgsnEiSh455rO5pELRdlDU78N1pX1DOUCT-wmiX54

### X/Twitter API
- Bearer Token: AAAAAAAAAAAAAAAAAAAAAJgz7gEAAAAAGhARDSQZDnC4lzlaGKSESttXpIQ%3Dy78WbanLgz98aIB3QLOcaV8kwPNCmuJEPKoG9tnhggL3RAXICd
- API Key (old, read-only): ohG81W0nvWlP8ProoO288RzDQ
- API Secret (old, read-only): THfluw36ttteJlMcsFP0ZNwPC0xwXsPlOSBNTow3FOmeSLJVMY
- Consumer Key (OAuth 1.0a, read+write): JO4W83UvzVGpQgU1uCBL2MBhF
- Consumer Secret (OAuth 1.0a, read+write): xGUOxKsGTFcdiKZ80wWZ4IMfQMdaVR9iRLo8V4xQY32lZjI9QB
- Access Token: 1931415117490495488-jDfuxsAB9C5tW5kVEa5tQmQuolsp78
- Access Token Secret: jzZIISyjKwES2kmls1J5p5h79CiVZHnQOJ2I3D3RqGr7W
- OAuth 2.0 Client ID: am1YSUI0QnFnc284VVU1emc1OXM6MTpjaQ
- OAuth 2.0 Client Secret: Eob98rPPn71VUoYfI8H2ZasWB-udJCEonLEh8e1MUSzQaYmpmP
- OAuth 2.0 Access Token: c2JuOFcyMm1MZ3BTUC1BNXQwdU1ENGE4QlVIY2xXUzJGMTFNV2U1YWhPYmxJOjE3NzEyMDk4NDczNTM6MTowOmF0OjE
- OAuth 2.0 Refresh Token: b3NQSm5mM3lEelZ1STJ1ZFhseG1uWE8xejU4NGZjQ1N0N01ZSkZlRk9BUE5COjE3NzEyMDk4NDczNTQ6MToxOnJ0OjE

### ORATS (Options Research & Technology Services)
- API Key: d45fad1e-06d6-4d76-85ab-b03b94666c95
- Dashboard: https://dashboard.orats.com/api-console
- Plan: $999/mo tier
- Docs: https://docs.orats.io
- Base URL: https://api.orats.io/datav2
- Auth: `?token=<KEY>` query param
- Rate limit: 100 req/min
- **Working endpoints (✅ 200):**
  - `/datav2/summaries` — SMV vol summaries, IV surface params, ex-earnings IV
  - `/datav2/cores` — core data (vol forecasts, market cap, put/call OI, IV 200MA)
  - `/datav2/ivrank` — IV rank & percentile (1m and 1y)
  - `/datav2/monies/implied` — implied vol surface by moneyness
  - `/datav2/monies/forecast` — forecast vol surface
  - `/datav2/hist/earnings` — earnings dates back to 1987
  - `/datav2/hist/splits` — stock split history
  - `/datav2/hist/dailies` — historical daily OHLC (use tradeDate=YYYY-MM-DD,YYYY-MM-DD range)
  - `/datav2/tickers` — 11,102 tickers with data ranges back to 2007
- **Denied (403 — may need higher tier or addon):**
  - `/datav2/strikes` — full options chain (CRITICAL — need this)
  - `/datav2/cores/general`, `/datav2/cores/earn`
  - `/datav2/dividend-forecast`
  - `/datav2/hist/divs`
- **Not found (404):**
  - `/datav2/hist/summaries`, `/datav2/hist/cores`, `/datav2/hist/hvs`, `/datav2/hist/ivrank`

### Massive API (Market Data - NOT orats)
- Base URL: https://api.massive.com
- Auth: `?apiKey=<KEY>` query param OR `Authorization: Bearer <KEY>` header
- Key stored in: /Volumes/Edrive/Projects/Options_probability/.env (MASSIVE_API_KEY)
- Docs: https://massive.com/docs/rest/quickstart
- Python client: https://github.com/massive-com/client-python
- Confirmed working endpoints:
  - `/v3/reference/dividends` ✅
  - `/v3/reference/tickers` ✅
  - `/v3/snapshot/options/{ticker}` ✅
  - `/v2/aggs/ticker/{ticker}/range/{mult}/{span}/{from}/{to}` ✅
  - `/v2/snapshot/locale/us/markets/stocks/tickers/{ticker}` ❌ NOT_AUTHORIZED (may need higher tier)
- Coverage: stocks, options, crypto, forex, indices (OHLC, snapshots, trades, quotes, flat files)

### Cloudflare DNS
- **Fermware.io Zone Token:** eqoL00-WMdDvRYbepq_XQabTnB0YbIfrJNR9hGZq
- **All Zones Token:** vs8saBwHO_tyWQ7JUIkxT8aaq1HwvJgtyb537oZS
- **Edit API Keys Token:** Tglt0A8rfCE6j5i68gve-HDi8hcD322IAWb-_RvX
- **API Base:** https://api.cloudflare.com/client/v4
- **Auth Header:** `Authorization: Bearer <token>`
- **Usage:** All Zones token for listing zones + editing DNS across all domains
- **Zone IDs:**
  - fermware.io: a2d7d0becf7987fc7320f33f0356eaa3
  - issueflow.ai: 1572196e9020dc6d97908c23f1a9d26a
  - protelynx.ai: 808c6eefecaeb2eaf1ec119bd5e9f7d0

### AudioPod
- API Key: ap_TmtAV5xQ93yUHUX-BF5ZjRCKZAgFnRdPHkva_CUryn0

### Twilio
- Account SID: ACa833891b8048e8f5c86553364c8cc792
- Auth Token: f2655aad9c805633950a8b7082c9cf75
- API Key SID: SKaefb8142ed97529b72e64fa1f63e5ec7
- API Key Secret: WXRJWisZZqM0wonqi1WXHrB1pbBOeLbl
- Phone Number: +13152734843

---

Add whatever helps you do your job. This is your cheat sheet.

<!-- antfarm:workflows -->
# Antfarm Workflows

Antfarm CLI (always use full path to avoid PATH issues):
`node ~/.openclaw/workspace/antfarm/dist/cli/cli.js`

Commands:
- Install: `node ~/.openclaw/workspace/antfarm/dist/cli/cli.js workflow install <name>`
- Run: `node ~/.openclaw/workspace/antfarm/dist/cli/cli.js workflow run <workflow-id> "<task>"`
- Status: `node ~/.openclaw/workspace/antfarm/dist/cli/cli.js workflow status "<task title>"`
- Logs: `node ~/.openclaw/workspace/antfarm/dist/cli/cli.js logs`

Workflows are self-advancing via per-agent cron jobs. No manual orchestration needed.
<!-- /antfarm:workflows -->

