# Combined Pulse Report — 2026-03-03 01:07

---
## pulse_check

## Disk
✅ Root disk at 5%
## Memory
Free pages: 114866
Memory delta vs last run: 35827 pages
## Git
Total uncommitted: 11 (agent-owned: 5)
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
- avg_last_duration_ms: 109052
- p95_last_duration_ms: 300043
- slow_jobs_over_60s: 19
- max_slow_job_ms: 323669
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 402
- gateway_embedded_api_rate_limit_unique_minutes(window): 56
- node_gateway_etimedout(window): 0
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 0
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 0
- gateway_telegram_chat_not_found(window): 0
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 1
- platform_signal_warnings: 0
## Issues
- d284dcac-c83d-4c77-b8dd-aac45c8eb5af | Memory Evolution Pass (every 6h) | status=error | consecutiveErrors=2 | stale=false | neverRan=false
## Platform Signals Requiring Attention
- ⚠️ embedded API rate-limit sustained 56 unique minutes (> 50); total lines=402

## Auto-Remediation
- ℹ️ Skipped gateway restart for embedded API rate-limit sustained (cooldown active, 3430s elapsed < 3600s, signal=56)

---
## memu_health_check

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=192ms)
- Latency samples(ms): 190 166 225 230 192
- p95 latency(ms): 230
✅ memU latency within target (<250ms median+p95): median=192ms, p95=230ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)

---
## memory_audit

## Summary
- files_scanned: 108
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

