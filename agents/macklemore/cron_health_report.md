# Cron Health Check — 2026-02-24 20:02

## Summary
- parser_mode: jobs.json
- jobs_enabled: 29
- jobs_running_now: 1
- jobs_with_issues: 0
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 32
- gateway_delivery_recovery_budget_exceeded(window_lines): 2
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 1
- gateway_telegram_chat_not_found(window): 0
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 0
- platform_signal_warnings: 2
## Delivery-budget-exceeded samples (no run id in log line)
- 2026-02-24T22:44:01.503Z [delivery-recovery] Recovery time budget exceeded — 8 entries deferred to next restart
- 2026-02-25T00:03:26.272Z [delivery-recovery] Recovery time budget exceeded — 8 entries deferred to next restart
🟡 Cron jobs healthy, but platform is degraded (warning-level signals)
## Platform Signals (Warnings)
- ⚠️ delivery recovery budget exceeded across 1 runs (warn >= 1); log lines=2
- ⚠️ embedded API rate-limit events 32 (warn >= 10)

## Auto-Remediation
- ℹ️ Skipped gateway restart (cooldown active, 3570s elapsed < 3600s)
