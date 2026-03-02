# Combined Pulse Report — 2026-03-02 05:04

---
## pulse_check

## Disk
✅ Root disk at 5%
## Memory
Free pages: 5690
Memory delta vs last run: -73349 pages
⚠️  Rapid memory decline (>5000 pages since last run, free<30000)
⚠️  Low free pages (<10000) — memory pressure risk
### Top Memory Processes
- 23915 openclaw-gateway 11.2 2818144
- 74820 /Applications/Go  3.2 795584
- 74824 /Applications/Go  2.3 587344
- 38901 /System/Library/  2.2 563344
-   638 /Applications/Go  1.9 467920
- 87136 opencode          1.7 430112
## Git
Total uncommitted: 10 (agent-owned: 5)
✅ Git clean enough
## EDrive
✅ EDrive mounted
## Railway
✅ Railway reachable
- Project: issueflow-backend
- Environment: production
- Service: ollama
## Gateway
✅ OpenClaw process running

---
## cron_health_check

## Summary
- parser_mode: jobs.json
- jobs_enabled: 46
- jobs_running_now: 1
- jobs_with_issues: 1
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 103190
- p95_last_duration_ms: 300056
- slow_jobs_over_60s: 21
- max_slow_job_ms: 323669
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 0
- gateway_embedded_api_rate_limit_unique_minutes(window): 0
- node_gateway_etimedout(window): 0
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 0
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 0
- gateway_telegram_chat_not_found(window): 0
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 0
- platform_signal_warnings: 0
## Issues
- fecff1bc-cf7a-47a3-9867-2af7c03ed61a | Workspace git sync (hourly) | status=error | consecutiveErrors=2 | stale=false | neverRan=false

---
## memu_health_check

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=142ms)
- Latency samples(ms): 131 466 142 151 126
- p95 latency(ms): 466
ℹ️  Isolated tail-latency spike (median=142ms, p95=466ms, samples>=250ms=1/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)

---
## memory_audit

## Summary
- files_scanned: 101
- expired_tags: 0
- expiring_soon(<=3d): 0
- invalid_expires_tags: 0
- low_confidence_entries: 0
- missing_confidence_candidates: 0
- missing_supersedes_candidates: 0

## Expired Tags
- none

## Expiring Soon (<=3 days)
- none

## Invalid [EXPIRES] Tags
- none

## Low Confidence Entries
- none

## Missing Confidence Tag (Candidates)
- none

## Missing [SUPERSEDES] Tag (Candidates)
- none

---
## cron_retry_autofix

