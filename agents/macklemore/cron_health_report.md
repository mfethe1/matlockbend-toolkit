# Cron Health Check — 2026-02-24 23:48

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
- gateway_embedded_api_rate_limit(window): 47
- node_gateway_etimedout(window): 499
- node_module_missing_ignore(window): 1
- node_module_missing_ignore_recovered_now: true
- gateway_delivery_recovery_budget_exceeded(window_lines): 4
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 1
- gateway_telegram_chat_not_found(window): 0
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 1
- platform_signal_warnings: 3
## Delivery-budget-exceeded samples (no run id in log line)
- 2026-02-25T01:59:00.072Z [delivery-recovery] Recovery time budget exceeded — 8 entries deferred to next restart
- 2026-02-25T02:16:41.089Z [delivery-recovery] Recovery time budget exceeded — 8 entries deferred to next restart
- 2026-02-25T03:02:53.447Z [delivery-recovery] Recovery time budget exceeded — 8 entries deferred to next restart
🛑 Cron jobs healthy, but platform signals show hard failures
## Platform Signals Requiring Attention
- ⚠️ node host gateway ETIMEDOUT events 499 (> 50)
## Platform Signals (Warnings)
- ⚠️ delivery recovery budget exceeded across 1 runs (warn >= 1); log lines=4
- ⚠️ embedded API rate-limit events 47 (warn >= 10)
- ⚠️ node module missing events 1 seen in logs, but ignore/index.js is present now

## Auto-Remediation
- ℹ️ Skipped gateway restart (cooldown active, 2750s elapsed < 3600s)
