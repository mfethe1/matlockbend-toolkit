# Cron Health Check — 2026-02-23 19:04

## Summary
- parser_mode: jobs.json
- jobs_enabled: 24
- jobs_running_now: 1
- jobs_with_issues: 0
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- delivery_target_autofixes_applied: 3
- gateway_embeddings_quota_errors(last2k): 0
- gateway_delivery_recovery_budget_exceeded(last2k): 31
- gateway_telegram_chat_not_found(last2k): 14
- platform_signal_issues: 2
## Top chat_not_found targets
- -1005257540090: 5
- @heartbeat: 2
✅ No cron failures/stale jobs detected
## Platform Signals Requiring Attention
- ⚠️ delivery recovery budget exceeded 31 times (> 20)
- ⚠️ telegram chat_not_found 14 times (> 10)
## Auto-Fixes Applied
- delivery.to | 241887d8-6b43-44f2-bbea-e8bb6736ee1f | Morning Trading Plan (Pre-Market) | -1005257540090 -> -5176175603
- delivery.to | 327db588-0b8c-4567-9324-809fd8998f32 | Weekly Strategy Optimization & Thesis Validation | -1005257540090 -> -5176175603
- delivery.to | bd8196f1-619a-4c86-ac29-f3e2dd8fad4f | Rosie Autonomous Trader (Hourly, Market Hours) | -1005257540090 -> -5176175603
