# Cron Health Check — 2026-02-27 22:03

## Summary
- parser_mode: jobs.json
- jobs_enabled: 44
- jobs_running_now: 1
- jobs_with_issues: 2
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 98829
- p95_last_duration_ms: 323669
- slow_jobs_over_60s: 17
- max_slow_job_ms: 775363
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 40
- gateway_embedded_api_rate_limit_unique_minutes(window): 11
- node_gateway_etimedout(window): 0
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 0
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 0
- gateway_telegram_chat_not_found(window): 4
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 0
- platform_signal_warnings: 2
## Top chat_not_found targets
- -1002381931352: 1
- -1002238867372: 1
## Issues
- df142ef6-dba0-4829-b44d-ecb11eb7697a | Lenny Hourly Self-Improvement | status=error | consecutiveErrors=2 | stale=false | neverRan=false
- 100d6ea9-145f-44ed-a470-409a4c904f24 | Macklemore OpenClaw Upstream Check (every 3h) | status=error | consecutiveErrors=4 | stale=false | neverRan=false
## Platform Signals (Warnings)
- ⚠️ telegram chat_not_found 4 times (warn >= 1)
- ⚠️ embedded API rate-limit sustained 11 unique minutes (warn >= 10); total lines=40
