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

