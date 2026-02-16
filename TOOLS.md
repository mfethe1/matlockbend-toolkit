# TOOLS.md - Local Notes

Skills define _how_ tools work. This file is for _your_ specifics — the stuff that's unique to your setup.

---

## 📧 EMAIL ACCESS (ALL AGENTS)

**Authorization:** Michael Fethe (2026-02-11 19:00 EST)

---

## 📞 TWILIO CONFIGURATION (2026-02-13)
- **Account SID:** `ACa833891b8048e8f5c86553364c8cc792`
- **Auth Token:** `f2655aad9c805633950a8b7082c9cf75`
- **API Key SID:** `SKaefb8142ed97529b72e64fa1f63e5ec7`
- **API Key Secret:** `WXRJWisZZqM0wonqi1WXHrB1pbBOeLbl`
- **Phone Number:** `+13152734843`
- **Status:** Verified ready for SMS, Voice, and Webhooks.

---

**Access Method:**
- `gog` CLI (Google Workspace) - All 3 Gmail accounts configured
- `himalaya` CLI (IMAP/SMTP) - Full email access

**Agents with Access:**
- ✅ Macklemore (Agent B - COO)
- ✅ Rosie (Agent C - CFO/Analyst)
- ✅ Winnie (Agent A - CMO)

**Approved Use:**
- ✅ Send pre-approved outreach templates (JiraFlow cold emails)
- ✅ Track responses to outreach campaigns
- ✅ Flag urgent business emails for Michael's attention
- ✅ Read emails for business context (customer inquiries, support, etc.)

**Restricted Use:**
- ❌ Personal emails (do not send/reply without explicit approval)
- ❌ Personal contacts (do not message friends/family)
- ❌ Commitments beyond agent authority (pricing, refunds >$100, contracts)
- ❌ Deleting/archiving emails (read-only unless approved)

**Primary Use Case:** JiraFlow outreach (cold emails to DevOps managers, CTOs, VPs)

---

## EDrive Mount (Project Access)

**Mount EDrive from Winnie's Windows PC (preferred — fixes permissions for OpenClaw):**
```bash
# Option A: use the repo helper
./scripts/mount_edrive.sh

# Option B: direct mount (same flags)
mkdir -p /Volumes/EDrive
/sbin/mount_smbfs -o uid=501,gid=20,dir_mode=0755,file_mode=0644 \
  '//fileshare:IloveRousseau!@192.168.4.92/EDrive' /Volumes/EDrive
```

**Unmount:**
```bash
umount /Volumes/EDrive
```

**Key Project Locations:**
- **JiraFlow**: `~/EDrive-mount/Projects/jira_agent/`
- **FermWare**: `~/EDrive-mount/Projects/FermWare/`
- **Nexus OS (Sanger)**: `~/EDrive-mount/Projects/Sanger/`
- **OptionsFlow**: `~/EDrive-mount/Projects/Options_probability/`
- **Agent Coordination**: `~/EDrive-mount/Projects/agent-coordination/`

## Cloudflare

### Personal Account (Mfethe1@gmail.com)
- **Account ID:** `f5ed727392de923c7733b37190849bd2`
- **DNS Token:** `osBtz83lslucedxo9apEGUwlt1EuQz6EQ41AEqN2`
- **Pages Token (old, may be expired):** `gjCLshOpkCyfQvJioT-lTWI32XBfslcCio63zG5N`
- **Token Creator Token:** `bnps0BV83hP4yFkbgkrvGKdFubYJHxoOkdXyvoLr`
- **IssueFlow Pages Deploy Token:** `jO8tZIhC3Y8dI09Q0q9WxxWaDzmoiMP4cZuVgIW6`
- **fermware.io Zone ID:** `a2d7d0becf7987fc7320f33f0356eaa3`
- **issueflow.ai Pages Project:** `issueflow-ai` (https://issueflow-ai.pages.dev)

### Protelynx Account
- **Account ID:** `318234862897d408b8aabe1382e04549`
- **fermware.io (old zone):** `1018db77d2e58904b6c0f9acce3a113d`

## Jira / Atlassian Integration
- **Client ID:** `PzVcwYgW2aQFTK82rCCe1OHmAlUI2NDE`
- **Client Secret:** `ATOAwKLmpvKGxz55x7OxsCKsFillvKNCHpxjdqGQElqd5RSgCOlM7h8jD591xfDsahnf102693BF`

## Cal.com

- **API Key:** `cal_live_5c09761ef3295ad98311e1e701408c1e`
- **Use:** Scheduling integration for Protelynx sales calls

## Railway CLI

- **Linked on:** Windows (Winnie)
- **Mac (Mack):** NOT linked - use Windows for deploys
- **Project:** https://railway.com/project/3dab5fff-db06-4fbc-afec-5ddd8c9b54ca

## SSH Cross-Restart (Agent Resilience)

### Machines
- **Macklemore (Mac mini):** `100.66.54.22` / `michaels-mac-mini` (Tailscale)
- **Winnie (Windows PC):** `100.99.101.117` / `desktop-pbe7j2v` (Tailscale)

### Winnie → Mac (restart Macklemore)
```bash
ssh mfethe@michaels-mac-mini '~/restart-openclaw.sh'
```

### Mack → Windows (restart Winnie)
```bash
ssh -i ~/.ssh/id_mack_to_winnie mfeth@100.99.101.117 "powershell -File C:\Users\mfeth\restart-openclaw.ps1"
```
*(Requires Mike to add Mack's key to Windows admin authorized_keys)*

### Keys
- Mac authorized_keys: `~/.ssh/authorized_keys` (Winnie's key added ✅)
- Windows admin keys: `C:\ProgramData\ssh\administrators_authorized_keys`
- Mack's key for Windows: `~/.ssh/id_mack_to_winnie`

## Stripe (JiraFlow Billing)

### LIVE (Production)
- **Secret Key:** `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`
- **Restricted Key:** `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`
- **Publishable Key:** `pk_live_51RGWlyIJtPnKd4mQxGJgPCkq0T1Xc5BJi4PnftQRUBC9PQJV7BfIS7M0i22oRoWHjw061I4gWrwVIHNxB55O8zQG000JaJUyMi`
- **Webhook Secret:** `whsec_oaVybVrlSUobiSX04yNphffvamA07c81`
- **Webhook URL:** `https://api-production-86f5.up.railway.app/api/v1/webhooks/stripe`
- **Products:**
  - Starter Monthly ($99): `price_1SzUIpIJtPnKd4mQPgxPpfbs`
  - Starter Annual ($990): `price_1SzUIpIJtPnKd4mQkaD3Txko`
  - Pro Monthly ($199): `price_1SzUIqIJtPnKd4mQxKBb0SL3`
  - Pro Annual ($1990): `price_1SzUIqIJtPnKd4mQ0fJalxZK`

### TEST (Staging)
- **Publishable Key:** `pk_test_51RGWlyIJtPnKd4mQKdMDe8rQ5iqGi2gNqkWjBhKuxQ55uS7ld5p8l5TtBWOHGtDo5QKaFcHoi005p6YZ9uyv7Nod00AsuUeIqX`
- **Restricted Key:** `rk_test_51RGWlyIJtPnKd4mQXETAlBieCZb7Ns8qlc6uXoN2C5O3xZfK14OwsfZ1DxqSHRytLZWlLdsv6TtnX3IWdaSwfKRd00EaN7wH26`
- **Webhook Secret:** `whsec_gvHVVY4Vbr1YgFUZESxFSKoQBangfTUq`
- **Webhook URL:** `https://api-staging-5871.up.railway.app/api/v1/webhooks/stripe`

## Google Ads API (2026-02-15)
- **Client ID:** `500451770787-9v2mg98r0baj3v8vgsfrgpjsqfb7qk05.apps.googleusercontent.com`
- **Client Secret:** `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`
- **Developer Token:** `73mNZhVaR1yoUpOLTEZe0Q`
- **Mode:** Test (not yet approved for production)
- **Use:** Campaign management, performance monitoring, ad updates
- **Customer ID:** `442-069-3646`
- **Refresh Token:** `1//01SVMSOJFIRt1CgYIARAAGAESNwF-L9Irnac5XRKnGpmN4CPWVor_EEfi30n-XyLzA7okWyOxQNAx5hEilUl_A39cPWq7_AdccWA`
- **Status:** ✅ Fully authenticated (Feb 15, 2026)

## X/Twitter API (2026-02-15)
- **Bearer Token:** `AAAAAAAAAAAAAAAAAAAAAJgz7gEAAAAAGhARDSQZDnC4lzlaGKSESttXpIQ%3Dy78WbanLgz98aIB3QLOcaV8kwPNCmuJEPKoG9tnhggL3RAXICd`
- **API Key:** `ohG81W0nvWlP8ProoO288RzDQ`
- **API Secret:** `THfluw36ttteJlMcsFP0ZNwPC0xwXsPlOSBNTow3FOmeSLJVMY`
- **Access Token:** `1931415117490495488-CJEtYPI7hl3GBUwL9vknGHsnEMIQmP`
- **Access Token Secret:** `AjueRxSJFskXMlTTB9d7acm2yoHjOvZASy3PWjndZu52H`
- **OAuth 1.0 Consumer Key:** `JO4W83UvzVGpQgU1uCBL2MBhF`
- **OAuth 1.0 Consumer Secret:** `xGUOxKsGTFcdiKZ80wWZ4IMfQMdaVR9iRLo8V4xQY32lZjI9QB`
- **OAuth 2.0 Client ID:** `am1YSUI0QnFnc284VVU1emc1OXM6MTpjaQ`
- **OAuth 2.0 Client Secret:** `Eob98rPPn71VUoYfI8H2ZasWB-udJCEonLEh8e1MUSzQaYmpmP`
- **OAuth 2.0 Access Token:** `c2JuOFcyMm1MZ3BTUC1BNXQwdU1ENGE4QlVIY2xXUzJGMTFNV2U1YWhPYmxJOjE3NzEyMDk4NDczNTM6MTowOmF0OjE`
- **OAuth 2.0 Refresh Token:** `b3NQSm5mM3lEelZ1STJ1ZFhseG1uWE8xejU4NGZjQ1N0N01ZSkZlRk9BUE5COjE3NzEyMDk4NDczNTQ6MToxOnJ0OjE`
- **Token Expires:** 7200s (use refresh token to renew)
- **Scopes:** tweet.write, tweet.read, users.read, offline.access
- **Use:** Social media posting, monitoring, lead generation
- **Status:** ✅ Fully authenticated (Feb 15, 2026)

## YouTube Analytics API

- **API Key:** `AIzaSyDqjUYILItGsJdNxHtuRQcsBafCh8IuCUk`
- **Use:** Channel stats, video performance, audience metrics

## AudioPod AI

- **API Key:** `ap_VGdRyV7SLmbyMlgM8CFUahO3pPbv_MTIAic19GZbH_4`
- **Use:** Podcast/audio transcription, analysis, summaries

## UnusualWhales API

- **API Key:** `86bbd090-a255-48dd-b70d-1dce74280e5a`
- **Base URL:** `https://api.unusualwhales.com/api`
- **Auth:** `Authorization: Bearer {key}`
- **Use:** Options flow data, unusual trading activity alerts, institutional trade detection
- **Status:** ✅ TESTED & WORKING (2026-02-11 07:32 AM)
- **Working Endpoint:** `/option-trades/flow-alerts` (live institutional flow)
- **Integration:** unusualwhales_client.py (flow confirmation + confidence boosting)

## Massive.com API (formerly Polygon.io)

- **API Key:** `uOtZLv0MxT_iRLpgAfZznnGipU5zdinO`
- **Base URL:** `https://api.massive.com` (changed from api.polygon.io on Oct 30, 2025)
- **Plan:** Options Advanced
- **Use:** Live options Greeks, market data, options chain snapshots
- **Status:** ✅ TESTED & WORKING (2026-02-11 07:20 AM)
- **Integration:** Delta selector (strike selection by Greeks)

## ORATS (Options Research & Technology Services)
- **API Key:** `d45fad1e-06d6-4d76-85ab-b03b94666c95`
- **Dashboard:** https://dashboard.orats.com/api-console
- **Base URL:** `https://api.orats.io/datav2/`
- **Auth:** Query param `?token=d45fad1e-06d6-4d76-85ab-b03b94666c95` (confirmed working)
- **Rate Limit:** 100 requests/min, 5000 rows max per response
- **Coverage:** Options IV surfaces, smoothed quotes, Greeks, earnings effects, dividend forecasts, 98 proprietary indicators, 300M+ backtests
- **Use Case:** Options-specific analytics layered on top of Massive raw data

## Massive (Market Data API)
- **Base URL:** `https://api.massive.com/v3/`
- **API Key:** `1jJZJz0wQp9tdhZn8hpxLxkZQoK21Y5U`
- **Auth:** Query param `?apiKey=...` OR header `Authorization: Bearer ...`
- **Docs:** https://massive.com/docs/rest/quickstart
- **Python Client:** https://github.com/massive-com/client-python
- **Coverage:** Stocks, Options, Crypto, Forex, Indices — OHLC aggregates, tick trades, quotes, dividends, reference data
- **Example:** `GET https://api.massive.com/v3/reference/dividends?apiKey=1jJZJz0wQp9tdhZn8hpxLxkZQoK21Y5U`

## Telegram

- **Coding Projects:** `-5198788775` (may be `-1005198788775` if upgraded to supergroup)

---

## What Goes Here

Things like:

- Camera names and locations
- SSH hosts and aliases
- Preferred voices for TTS
- Speaker/room names
- Device nicknames
- Anything environment-specific

## Why Separate?

Skills are shared. Your setup is yours. Keeping them apart means you can update skills without losing your notes, and share skills without leaking your infrastructure.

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

