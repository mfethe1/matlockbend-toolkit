# Cron Health Check — 2026-02-27 18:04

## Summary
- parser_mode: jobs.json
- jobs_enabled: 44
- jobs_running_now: 2
- jobs_with_issues: 1
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 60309
- p95_last_duration_ms: 127698
- slow_jobs_over_60s: 13
- max_slow_job_ms: 323669
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 316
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
- -1002381931352: 1
## Issues
- 100d6ea9-145f-44ed-a470-409a4c904f24 | Macklemore OpenClaw Upstream Check (every 3h) | status=error | consecutiveErrors=2 | stale=false | neverRan=false
## Platform Signals Requiring Attention
- ⚠️ embedded API rate-limit sustained 65 unique minutes (> 50); total lines=316
## Platform Signals (Warnings)
- ⚠️ telegram chat_not_found 2 times (warn >= 1)
