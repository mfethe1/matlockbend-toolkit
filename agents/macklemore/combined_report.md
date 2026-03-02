# Combined Pulse Report — 2026-03-02 08:05

---
## pulse_check

## Disk
✅ Root disk at 5%
## Memory
Free pages: 12340
Memory delta vs last run: -66699 pages
⚠️  Rapid memory decline (>5000 pages since last run, free<30000)
## Git
Total uncommitted: 9 (agent-owned: 3)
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
- avg_last_duration_ms: 131263
- p95_last_duration_ms: 338007
- slow_jobs_over_60s: 23
- max_slow_job_ms: 340360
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
- b76143f1-48d2-41c3-8d5c-dc4cef7af349 | PM & Tech Lead 2-Hour Sync | status=error | consecutiveErrors=2 | stale=false | neverRan=false

---
## memu_health_check

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=199ms)
- Latency samples(ms): 148 199 249 220 164
- p95 latency(ms): 249
✅ memU latency within target (<250ms median+p95): median=199ms, p95=249ms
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

