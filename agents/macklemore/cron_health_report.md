# Cron Health Check — 2026-02-25 18:47

## Summary
- parser_mode: jobs.json
- jobs_enabled: 48
- jobs_running_now: 0
- jobs_with_issues: 0
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 120
- node_gateway_etimedout(window): 1280
- node_module_missing_ignore(window): 1
- node_module_missing_ignore_recovered_now: true
- gateway_delivery_recovery_budget_exceeded(window_lines): 6
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 1
- gateway_telegram_chat_not_found(window): 0
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 2
- platform_signal_warnings: 2
## Delivery-budget-exceeded samples (no run id in log line)
- 2026-02-25T20:47:18.608Z [delivery-recovery] Recovery time budget exceeded — 8 entries deferred to next restart
- 2026-02-25T20:47:29.322Z [delivery-recovery] Recovery time budget exceeded — 8 entries deferred to next restart
- 2026-02-25T21:47:08.936Z [delivery-recovery] Recovery time budget exceeded — 8 entries deferred to next restart
🛑 Cron jobs healthy, but platform signals show hard failures
## Platform Signals Requiring Attention
- ⚠️ embedded API rate-limit events 120 (> 50)
- ⚠️ node host gateway ETIMEDOUT events 1280 (> 50)
## Platform Signals (Warnings)
- ⚠️ delivery recovery budget exceeded across 1 runs (warn >= 1); log lines=6
- ⚠️ node module missing events 1 seen in logs, but ignore/index.js is present now

## Auto-Remediation
- ℹ️ Skipped gateway restart for delivery recovery budget signal (cooldown active, 3469s elapsed < 3600s, signal=1)
- ℹ️ Skipped gateway restart for node gateway ETIMEDOUT spike (cooldown active, 5s elapsed < 900s, signal=1280)
