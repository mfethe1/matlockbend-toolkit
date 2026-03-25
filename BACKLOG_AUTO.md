## Tier3 Weekly E2E — Remediation List (2026-03-23 11:04 AM EST)

### FAILURES

**Cron Errors (consecutiveErrors=1):**
- Tier2 Weekly Live LLM Tests
- Lenny Cache Metrics Logger (Hourly)
- Macklemore Hourly Self-Improvement
- BuildBid Daily Pressure Test
- Daily elite options debate brief
- API Cost Monitor (Weekly Monday)

**Stale Jobs:**
- memu watchdog — 85.8 min stale (limit: 60 min)
- PM Review — BuildBid (Weekly Monday 10 AM) — 8499 min stale (limit: 2880 min)
- Tier3 Weekly End-to-End Messaging Tests — 10113 min stale (limit: 2880 min)

**Overdue (lenny_guard):**
- Rosie Hourly Self-Improvement — overdue 33m
- Macklemore Edrive Sync — overdue 25m
- Rare Agent Work stale PR/merge-health watcher — overdue 24m

**System:**
- memu: diag_failed
- gateway: invalid config — config reload skipped
- ready: worker degraded (streak=7)
- gateway: chat not found / group chat upgraded

### NEXT_FIX
1. Fix gateway invalid config — inspect and correct openclaw gateway config, reload
2. Fix memu diag — check memu service health, restart if needed (`curl http://localhost:8000/health`)
3. Re-run failed cron jobs manually after gateway/memu fixed: `cron run <jobId>` for each consecutiveErrors job
4. Check worker degraded streak=7 — likely downstream of gateway/memu issues; should self-clear post-fix
5. Investigate stale memu watchdog — likely same root cause as memu diag_failed
6. BuildBid PM Review & Tier3 self-stale: normal (first runs after long gap) — monitor next cycle

## 2026-03-23 12:05 — Lenny sync

- **A4 DONE** (confirmed via code audit 2026-03-23): `src/app/dashboard/page.tsx` has live ITB invites + submissions panel with server DB queries via Supabase. "Sub-Contractor ITB Management Coming Soon" placeholder is gone. No open branch needed.


## 2026-03-24 09:07 AM EDT — Lenny daily check-in auto-note

- Overnight email sweep: no unread mail in `protelynx` or `work` inboxes via Himalaya; latest Protelynx inbox items are older Drive/Stripe/Cprime threads, nothing new overnight.
- Railway/memU pulse: `memu_watchdog` returned `NO_UPDATE`; OpenClaw gateway running; IssueFlow `/health` returned 200 healthy.
- Revenue/progress: latest recorded growth review still says 6 weeks at $0 and no verified outreach/ads/demo-funnel execution; no new leads or customer-interest evidence found in current memory/status files.
- Google Ads: not accessible from this lane right now — required env vars `GOOGLE_ADS_CLIENT_SECRET` and `GOOGLE_ADS_REFRESH_TOKEN` are missing locally.
- Coordination risk: Winnie/Macklemore/Rosie status files are stale (~19h+), so there is no fresh website/channel update from other lanes this morning.
- Opportunity: highest-leverage move remains IssueFlow outreach execution / demo-funnel work, not more infra.

## 2026-03-24 14:02 EDT — Pulse auto-note (status + Railway health)
- Railway-facing memU health OK: 8145 memories; DB/schema/vector healthy.
- IssueFlow Railway root reachable (HTTP 307).
- Railway CLI auth still broken from this host: token unauthorized even when read from ~/.openclaw/secrets/railway_token first line.
- Lane status freshness still stale: Macklemore 2026-03-23T17:23:33Z, Rosie 2026-03-22T18:32:00Z, Winnie has no current timestamp in status/winnie.json.
- Existing auto backlog still shows gateway invalid config, memu diag_failed, worker degraded streak, and stale cron/watchdog items.
- No canonical BACKLOG.md edits made.

## 2026-03-24 15:03 EDT — Pulse auto-note (status + Railway health)
- Railway-facing memU health still OK: 8167 memories; DB/schema/vector healthy.
- IssueFlow Railway root still reachable (HTTP 307).
- Local memU still down on this host (`localhost:8000` connect failed).
- Production memU search still unauthorized from this host (`401 Invalid memU API key`).
- Railway CLI auth still unauthorized using ~/.openclaw/secrets/railway_token first line.
- Lane status freshness unchanged/stale: Macklemore 2026-03-23T17:23:33Z, Rosie 2026-03-22T18:32:00Z, Winnie missing current timestamp.
- No canonical BACKLOG.md edits made.

## 2026-03-24 17:02 EDT — Pulse auto-note (status + Railway health)
- Railway-facing memU health still OK: 8193 memories; DB/schema/vector healthy.
- IssueFlow Railway root still reachable (HTTP 307).
- Local memU still down on this host (`localhost:8000` connect failed).
- Production memU search still unauthorized from this host (`401 Invalid memU API key`).
- Railway CLI auth still unauthorized using ~/.openclaw/secrets/railway_token first line.
- Lane status freshness unchanged/stale: Macklemore 2026-03-23T17:23:33Z, Rosie 2026-03-22T18:32:00Z, Winnie missing current timestamp.
- No canonical BACKLOG.md edits made.

## 2026-03-24 18:02 EDT — Pulse auto-note (status + Railway health)
- Railway-facing memU health still OK: 8216 memories; DB/schema/vector healthy.
- IssueFlow Railway root still reachable (HTTP 307).
- Local memU still down on this host (`localhost:8000` connect failed).
- Production memU search still unauthorized from this host (`401 Invalid memU API key`).
- Railway CLI auth still unauthorized using ~/.openclaw/secrets/railway_token first line.
- Lane status freshness unchanged/stale: Macklemore 2026-03-23T17:23:33Z, Rosie 2026-03-22T18:32:00Z, Winnie missing current timestamp.
- No canonical BACKLOG.md edits made.

## 2026-03-24 19:02 EDT — Pulse auto-note (status + Railway health)
- Railway-facing memU health still OK: 8231 memories; DB/schema/vector healthy.
- IssueFlow Railway root still reachable (HTTP 307).
- Local memU still down on this host (`localhost:8000` connect failed).
- Production memU search still unauthorized from this host (`401 Invalid memU API key`).
- Railway CLI auth still unauthorized using ~/.openclaw/secrets/railway_token first line.
- Lane status freshness unchanged/stale: Macklemore 2026-03-23T17:23:33Z, Rosie 2026-03-22T18:32:00Z, Winnie missing current timestamp.
- No canonical BACKLOG.md edits made.

## 2026-03-24 20:02 EDT — Pulse auto-note (status + Railway health)
- Local memU recovered on this host: `http://localhost:8000/health` returned healthy.
- Railway-facing memU health still OK: 8250 memories; DB/schema/vector healthy.
- IssueFlow Railway root still reachable (HTTP 307).
- Production memU search still unauthorized from this host (`401 Invalid memU API key`).
- Railway CLI auth still unauthorized using ~/.openclaw/secrets/railway_token first line.
- Lane status freshness unchanged/stale: Macklemore 2026-03-23T17:23:33Z, Rosie 2026-03-22T18:32:00Z, Winnie missing current timestamp.
- No canonical BACKLOG.md edits made.

## 2026-03-24 21:02 EDT — Pulse auto-note (status + Railway health)
- Railway-facing memU health still OK: 8264 memories; DB/schema/vector healthy.
- IssueFlow Railway root still reachable (HTTP 307).
- Local memU regressed again on this host (`localhost:8000` connect failed).
- Local `/search/recall` smoke also failed due to localhost service down.
- Railway CLI auth still unauthorized using ~/.openclaw/secrets/railway_token first line.
- Lane status freshness unchanged/stale: Macklemore 2026-03-23T17:23:33Z, Rosie 2026-03-22T18:32:00Z, Winnie missing current timestamp.
- No canonical BACKLOG.md edits made.
- [ ] **URGENT:** Railway service degraded: `[jiraflow/api] worker: heartbeat missing (background jobs not processing)` (Logged: 2026-03-25 15:05:06 UTC by Lenny)
  - Requires Railway token rotation or fix in `~/.openclaw/secrets/railway_token`
  - Coordinate with Macklemore to resolve and reboot worker.



## 2026-03-25 13:02 EDT — Pulse auto-note (status + Railway health)
- Railway health still degraded: `[jiraflow/api] worker: heartbeat missing (background jobs not processing)`.
- Railway CLI auth still broken from this host: `Invalid RAILWAY_TOKEN` when using `~/.openclaw/secrets/railway_token` first line.
- Lenny status is fresh (`2026-03-25T16:34:00Z`), but other lane status files remain stale: Macklemore `2026-03-23T17:23:33Z`, Winnie `2026-03-23T13:28:00-04:00`, Rosie `2026-03-23T17:18:00Z`.
- No canonical `BACKLOG.md` edits made.

## 2026-03-25 14:02 EDT — Pulse auto-note (status + Railway health)
- Local memU health OK: `http://localhost:8000/health` returned `200 healthy`.
- Railway-facing memU health OK: `https://api-production-86f5.up.railway.app/api/v1/memu/health` returned `200` with `total_memories=8411`.
- Railway health still degraded: `[jiraflow/api] worker: heartbeat missing (background jobs not processing)`.
- Railway CLI auth still broken from this host: `Invalid RAILWAY_TOKEN` when using `~/.openclaw/secrets/railway_token` first line.
- Lane status freshness still stale outside Lenny: Macklemore `2026-03-23T17:23:33Z`, Winnie `2026-03-23T13:28:00-04:00`, Rosie `2026-03-23T17:18:00Z`.
- No canonical `BACKLOG.md` edits made.

## 2026-03-25 15:03 EDT — Pulse auto-note (status + Railway health)
- Railway health still degraded: `[jiraflow/api] worker: heartbeat missing (background jobs not processing)`.
- Railway CLI auth still broken from this host: `Invalid RAILWAY_TOKEN` when using `~/.openclaw/secrets/railway_token` first line.
- Lane status freshness still stale outside Lenny: Macklemore `2026-03-23T17:23:33Z`, Winnie `2026-03-23T13:28:00-04:00`, Rosie `2026-03-23T17:18:00Z`.
- No canonical `BACKLOG.md` edits made.

## 2026-03-25 16:02 EDT — Pulse auto-note (status + Railway health)
- Railway health monitor still degraded: `[jiraflow/api] worker: heartbeat missing (background jobs not processing)`.
- Railway CLI auth still broken from this host: token in `~/.openclaw/secrets/railway_token` returns `Invalid RAILWAY_TOKEN`.
- Lane status freshness still stale outside Lenny: `status/winnie.json`, `status/rosie.json`, and `status/macklemore.json` have not been refreshed today.
- No canonical BACKLOG.md edits made.

## 2026-03-25 17:02 ET — Lenny pulse auto-log
- Production memU healthy: `https://api-production-86f5.up.railway.app/api/v1/memu/health` returned 200.
- Local memU down on this host: `http://localhost:8000/health` returned connection refused.
- `jiraflow/api` still degraded: worker heartbeat missing / background jobs not processing.
- Railway CLI still blocked locally: `Invalid RAILWAY_TOKEN`.
- LaunchAgent check: `com.openclaw.memory-learning` is loaded, but it targets production memU via `MEMU_BASE_URL=https://api-production-86f5.up.railway.app`, so it is not the missing localhost:8000 server.

## 2026-03-25 17:06 ET — Lenny pulse auto-log
- Local memU recovered on this host via native start from `workspace/fumemory`: `uv run uvicorn memu.api:app --host 0.0.0.0 --port 8000`
- Verification: `http://localhost:8000/health` returned `200 {"status":"healthy","version":"0.1.0"}`
- `jiraflow/api` still degraded: worker heartbeat missing / background jobs not processing.
- Railway CLI still blocked locally: `Invalid RAILWAY_TOKEN`.
- Follow-up needed: decide durable owner for local memU on port 8000 (current recovery is process-level, not managed by launchd).
