# LEARNINGS.md

Captured corrections and insights from user feedback.

## Entry template
- Date:
- Context:
- Correction/Learning:
- Action taken:
- Verification:
- [CONFIDENCE: high|medium|low]
- [SUPERSEDES: <entry-id-or-null>]
- [EXPIRES: <date-or-null>]

---

## 2026-02-27 — Daily Platform Health Review

### Cron Reliability
- **42 cron jobs total**, 8 in `error` state (19% failure rate)
- Error jobs: Daily Innovation Scout, iOS upstream sync, X Reply Monitor, X Midday Post, X Evening Post, JiraFlow Outreach, QMD Chrome Extension, Daily System Maintenance
- 2 jobs `idle` (never ran): memory:weekly-synthesis, Tier2/Tier3 weekly jobs
- **Assessment:** X-related jobs consistently failing (likely free-tier API limitation). Innovation Scout + iOS sync need investigation.

### Storage
- Boot disk: 5% used (276Gi free) ✅ healthy
- Edrive: 33% used (2.4Ti free) ✅ healthy
- Workspace: 17G (growing — monitor quarterly)
- .openclaw: 1.2G ✅

### Sessions
- 481 active sessions — high count, may indicate session leak or lack of cleanup
- Main group session at 81% context (163k/200k) — approaching limit

### Infrastructure
- Gateway: running, reachable (9ms) ✅
- Telegram: OK ✅
- Node service: not loaded ⚠️ (may be intentional)
- OpenClaw version current (2026.2.26) ✅

### Security
- 1 WARN: multi-user setup heuristic (known, Telegram group policy)
- No critical findings ✅

- [CONFIDENCE: high]
- [EXPIRES: 2026-03-06]
