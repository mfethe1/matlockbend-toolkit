# Cron Health Check — 2026-02-27 20:02

## Summary
- parser_mode: jobs.json
- jobs_enabled: 44
- jobs_running_now: 1
- jobs_with_issues: 3
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 76916
- p95_last_duration_ms: 262496
- slow_jobs_over_60s: 17
- max_slow_job_ms: 416473
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 84
- gateway_embedded_api_rate_limit_unique_minutes(window): 19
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
- 4f221ef9-2e3d-41a6-9b1b-d1222f5691f8 | Macklemore Hourly Self-Improvement | status=error | consecutiveErrors=2 | stale=false | neverRan=false
- 4f833df5-eefc-4065-8eb9-6f24b5af6d57 | Shared-state rollout update (every 2h) | status=error | consecutiveErrors=2 | stale=false | neverRan=false
- 100d6ea9-145f-44ed-a470-409a4c904f24 | Macklemore OpenClaw Upstream Check (every 3h) | status=error | consecutiveErrors=3 | stale=false | neverRan=false
## Platform Signals (Warnings)
- ⚠️ embedded API rate-limit sustained 19 unique minutes (warn >= 10); total lines=84
