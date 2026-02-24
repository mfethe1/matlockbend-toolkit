# Cron Health Check — 2026-02-24 08:02

## Summary
- parser_mode: jobs.json
- jobs_enabled: 24
- jobs_running_now: 1
- jobs_with_issues: 1
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_delivery_recovery_budget_exceeded(window): 2
- gateway_telegram_chat_not_found(window): 5
- platform_signal_issues: 0
- platform_signal_warnings: 2
## Top chat_not_found targets
- -1005257540090: 2
## Issues
- 241887d8-6b43-44f2-bbea-e8bb6736ee1f | Morning Trading Plan (Pre-Market) | status=error | consecutiveErrors=1 | stale=false | neverRan=false
## Platform Signals (Warnings)
- ⚠️ delivery recovery budget exceeded 2 times (warn >= 1)
- ⚠️ telegram chat_not_found 5 times (warn >= 1)
