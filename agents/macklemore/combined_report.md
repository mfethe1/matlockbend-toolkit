# Combined Pulse Report — 2026-03-02 09:27

---
## pulse_check

## Disk
✅ Root disk at 5%
## Memory
Free pages: 79472
Memory delta vs last run: 433 pages
## Git
Total uncommitted: 14 (agent-owned: 4)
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
- jobs_running_now: 4
- jobs_with_issues: 2
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 133751
- p95_last_duration_ms: 300035
- slow_jobs_over_60s: 27
- max_slow_job_ms: 323669
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 1
- gateway_embedded_api_rate_limit_unique_minutes(window): 1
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
- 4d33dfc4-d5db-4447-9afe-4afd169038db | Macklemore Continuous Improvement (1,4,7...) | status=error | consecutiveErrors=2 | stale=false | neverRan=false
- b76143f1-48d2-41c3-8d5c-dc4cef7af349 | PM & Tech Lead 2-Hour Sync | status=error | consecutiveErrors=2 | stale=false | neverRan=false

---
## memu_health_check

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=172ms)
- Latency samples(ms): 132 441 188 167 172
- p95 latency(ms): 441
ℹ️  Isolated tail-latency spike (median=172ms, p95=441ms, samples>=250ms=1/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)

---
## memory_audit

## Summary
- files_scanned: 103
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

