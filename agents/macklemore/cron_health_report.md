# Cron Health Check — 2026-02-28 09:04

## Summary
- parser_mode: jobs.json
- jobs_enabled: 41
- jobs_running_now: 1
- jobs_with_issues: 3
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 74406
- p95_last_duration_ms: 264090
- slow_jobs_over_60s: 16
- max_slow_job_ms: 323669
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 44
- gateway_embedded_api_rate_limit_unique_minutes(window): 9
- node_gateway_etimedout(window): 0
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 0
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 0
- gateway_telegram_chat_not_found(window): 1
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 0
- platform_signal_warnings: 1
## Issues
- 947b5fa8-7cf3-46bb-8eba-b38b1e619c8d | Winnie Hourly Self-Improvement | status=error | consecutiveErrors=2 | stale=false | neverRan=false
- df142ef6-dba0-4829-b44d-ecb11eb7697a | Lenny Hourly Self-Improvement | status=error | consecutiveErrors=3 | stale=false | neverRan=false
- c8532140-1601-434d-a8c3-b1ab8faeaceb | BuildBid 2h backlog pull + subagent fanout | status=error | consecutiveErrors=2 | stale=false | neverRan=false
## Platform Signals (Warnings)
- ⚠️ telegram chat_not_found 1 times (warn >= 1)
