# Cron Health Check — 2026-02-27 07:03

## Summary
- parser_mode: jobs.json
- jobs_enabled: 47
- jobs_running_now: 1
- jobs_with_issues: 2
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 59889
- p95_last_duration_ms: 270019
- slow_jobs_over_60s: 10
- max_slow_job_ms: 600037
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 213
- gateway_embedded_api_rate_limit_unique_minutes(window): 42
- node_gateway_etimedout(window): 0
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 0
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 0
- gateway_telegram_chat_not_found(window): 0
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 0
- platform_signal_warnings: 1
## Issues
- bd8196f1-619a-4c86-ac29-f3e2dd8fad4f | Rosie Autonomous Trader (Hourly, Market Hours) | status=error | consecutiveErrors=8 | stale=false | neverRan=false
- e45b68d8-1d65-474e-90aa-504feabe91d3 | X Reply Monitor | status=error | consecutiveErrors=3 | stale=false | neverRan=false
## Platform Signals (Warnings)
- ⚠️ embedded API rate-limit sustained 42 unique minutes (warn >= 10); total lines=213
