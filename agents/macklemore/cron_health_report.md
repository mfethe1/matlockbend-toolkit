# Cron Health Check — 2026-03-06 10:06

## Summary
- parser_mode: jobs.json
- jobs_enabled: 39
- jobs_running_now: 1
- jobs_with_issues: 0
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 128395
- p95_last_duration_ms: 325638
- slow_jobs_over_60s: 17
- max_slow_job_ms: 1200033
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 40
- gateway_embedded_api_rate_limit_unique_minutes(window): 5
- node_gateway_etimedout(window): 0
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 0
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 0
- gateway_telegram_chat_not_found(window): 6
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 0
- platform_signal_warnings: 1
## Top chat_not_found targets
- -1005176175603: 3
🟡 Cron jobs healthy, but platform is degraded (warning-level signals)
## Platform Signals (Warnings)
- ⚠️ telegram chat_not_found 6 times (warn >= 1)
