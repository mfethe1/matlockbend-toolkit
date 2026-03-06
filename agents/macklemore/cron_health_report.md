# Cron Health Check — 2026-03-06 15:04

## Summary
- parser_mode: jobs.json
- jobs_enabled: 37
- jobs_running_now: 1
- jobs_with_issues: 0
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 112345
- p95_last_duration_ms: 280333
- slow_jobs_over_60s: 14
- max_slow_job_ms: 1200033
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 356
- gateway_embedded_api_rate_limit_unique_minutes(window): 41
- node_gateway_etimedout(window): 0
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 0
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 0
- gateway_telegram_chat_not_found(window): 0
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 0
- platform_signal_warnings: 1
🟡 Cron jobs healthy, but platform is degraded (warning-level signals)
## Platform Signals (Warnings)
- ⚠️ embedded API rate-limit sustained 41 unique minutes (warn >= 10); total lines=356

## Auto-Remediation
- ℹ️ Skipped gateway restart for embedded API rate-limit sustained (cooldown active, 3596s elapsed < 3600s, signal=41)
