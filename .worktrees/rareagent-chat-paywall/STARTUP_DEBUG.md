# JiraFlow Startup Debugging
**Status:** Failed to launch via Docker and Native.

## 1. Docker Failure
`error getting credentials - err: exit status 1`
- Likely `docker-credential-desktop.exe` failing in SSH session.
- **Fix:** Run from RDP/GUI session, or disable secure cred store in Docker config.

## 2. Native Failure
`start /B` executed but port 8000 not reachable.
- **Check logs:** `E:\Projects\jira_agent\server.log` (if it exists)
- **Check dependencies:** `pip install -r requirements.txt` might be needed if venv is stale.
- **Check firewall:** Allow port 8000.

## 3. Stripe Config
**SUCCESS:** Keys injected into `.env`.
- `BILLING_STRIPE_SECRET_KEY` ✅
- `BILLING_STRIPE_PUBLISHABLE_KEY` ✅
- `BILLING_STRIPE_WEBHOOK_SECRET` ⚠️ (Value `?2BZ...` looks suspicious, might be password instead of whsec)

## Action Plan
1. Try running manually in PowerShell window on Windows machine.
2. Validate Webhook Secret (should start with `whsec_`).
3. Verify Postgres/Redis are running (Docker dependencies).
