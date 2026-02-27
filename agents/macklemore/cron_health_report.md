# Cron Health Check — 2026-02-27 13:03

## Summary
- parser_mode: jobs.json
- jobs_enabled: 49
- jobs_running_now: 1
- jobs_with_issues: 0
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 42482
- p95_last_duration_ms: 108045
- slow_jobs_over_60s: 10
- max_slow_job_ms: 146338
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 345
- gateway_embedded_api_rate_limit_unique_minutes(window): 65
- node_gateway_etimedout(window): 0
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 0
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 0
- gateway_telegram_chat_not_found(window): 2
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 1
- platform_signal_warnings: 1
## Top chat_not_found targets
- -1002498495498: 1
🛑 Cron jobs healthy, but platform signals show hard failures
## Platform Signals Requiring Attention
- ⚠️ embedded API rate-limit sustained 65 unique minutes (> 50); total lines=345
## Platform Signals (Warnings)
- ⚠️ telegram chat_not_found 2 times (warn >= 1)
