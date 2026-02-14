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

