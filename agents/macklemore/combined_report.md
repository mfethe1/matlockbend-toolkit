# Combined Pulse Report — 2026-03-02 07:04

---
## pulse_check

## Disk
✅ Root disk at 5%
## Memory
Free pages: 77502
Memory delta vs last run: -1537 pages
## Git
Total uncommitted: 9 (agent-owned: 2)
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
- jobs_with_issues: 0
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 123847
- p95_last_duration_ms: 350994
- slow_jobs_over_60s: 22
- max_slow_job_ms: 422276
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
✅ No cron failures/stale jobs detected

---
## memu_health_check

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=171ms)
- Latency samples(ms): 168 160 186 317 171
- p95 latency(ms): 317
ℹ️  Isolated tail-latency spike (median=171ms, p95=317ms, samples>=250ms=1/5); not paging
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

