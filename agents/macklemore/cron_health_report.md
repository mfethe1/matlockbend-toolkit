# Cron Health Check — 2026-02-25 22:47

## Summary
- parser_mode: jobs.json
- jobs_enabled: 48
- jobs_running_now: 1
- jobs_with_issues: 0
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 128
- node_gateway_etimedout(window): 1
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 13
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 1
- gateway_telegram_chat_not_found(window): 0
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 1
- platform_signal_warnings: 1
## Delivery-budget-exceeded samples (no run id in log line)
- 2026-02-26T01:30:55.333Z [delivery-recovery] Recovery time budget exceeded — 8 entries deferred to next restart
- 2026-02-26T01:31:51.114Z [delivery-recovery] Recovery time budget exceeded — 8 entries deferred to next restart
- 2026-02-26T01:32:38.195Z [delivery-recovery] Recovery time budget exceeded — 8 entries deferred to next restart
🛑 Cron jobs healthy, but platform signals show hard failures
## Platform Signals Requiring Attention
- ⚠️ embedded API rate-limit events 128 (> 50)
## Platform Signals (Warnings)
- ⚠️ delivery recovery budget exceeded across 1 runs (warn >= 1); log lines=13

## Auto-Remediation
- ℹ️ Skipped gateway restart for delivery recovery budget signal (cooldown active, 3025s elapsed < 3600s, signal=1)
