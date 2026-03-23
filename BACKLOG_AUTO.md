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
