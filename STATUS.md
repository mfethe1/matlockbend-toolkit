# STATUS.md (Bulletin Board)

**Last updated:** 2026-03-01

## Purpose
Single source-of-truth bulletin board. Write updates here first, then (only if needed) ping other agents to read this file.

## Current Mode / Guardrails
- WhatsApp thread is **context intake + sparse, high-signal output only**.
- **No external actions** (sends, deploys, rotations, restarts, config changes) unless Mike explicitly says **GO**.
- **No Telegram posting** from this WhatsApp-bound session.
- **Monitor-only** posture overnight unless an explicitly actionable exception occurs.

## Top Blockers (need inputs/GO)
1) **Security triage** (GitHub SSH key added / Stripe keys created / Brave login attempt / any Google/Cloudflare alerts)
   - Needed: **Subject + timestamp** lines from main Gmail for each alert.
2) **JiraFlow worker heartbeat degraded**
   - Needed: Railway **worker service name + last ~100–200 log lines** (UI copy). Diagnose-only until GO.
3) **Schwab 91337M104** non-tradable position ("registration revoked")
   - Needed: Schwab back-office case **case # / desk / ETA / tax note**. Closure criterion: **back-office disposition/removal from Positions**.
4) **gog OAuth invalid_grant**
   - Blocked pending GO + re-auth path selection.

## Ground Truth Notes
- **Outreach:** Verified **3/10 sent** (send log), not 10/10.
- **Trading:** Schwab token auto-refresh has been repeatedly **SUCCESS** (multiple cycles observed).
- **Stop-loss noise:** 91337M104 stop-loss triggers are numerically correct but operationally **back-office-only**.

## BuildBid 3D Rendering Pipeline Update (2026-03-01)
- [x] Researched `web-ifc-three` parsing in Next.js App Router for the BuildBid 3D rendering pipeline.
- [x] Drafted technical implementation spec for contextual trade highlighting and dynamic model loading (`memory/buildbid-3d-dynamic-loading-spec.md`).

## Pending (do not execute without GO)
- Resume remaining 7 outreach sends.
- Any security remediation (revoke/rotate/password changes) beyond user-led actions.
- Railway login/redeploy/restart.
- Any cron/job edits (PowerShell fixes, reminder suppression, reroutes).