# Cron Health Check — 2026-02-26 23:10

## Summary
- parser_mode: jobs.json
- jobs_enabled: 48
- jobs_running_now: 3
- jobs_with_issues: 5
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 66
- gateway_embedded_api_rate_limit_unique_minutes(window): 46
- node_gateway_etimedout(window): 0
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 3
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 1
- gateway_telegram_chat_not_found(window): 1
- gateway_telegram_chat_not_found_legacy_alias(window): 3
- platform_signal_issues: 0
- platform_signal_warnings: 3
## Delivery-budget-exceeded samples (no run id in log line)
- 2026-02-27T02:01:52.004Z [delivery-recovery] Recovery time budget exceeded — 8 entries deferred to next restart
- 2026-02-27T02:50:14.328Z [delivery-recovery] Recovery time budget exceeded — 9 entries deferred to next restart
- 2026-02-27T02:53:14.676Z [delivery-recovery] Recovery time budget exceeded — 9 entries deferred to next restart
## Issues
- bd8196f1-619a-4c86-ac29-f3e2dd8fad4f | Rosie Autonomous Trader (Hourly, Market Hours) | status=error | consecutiveErrors=8 | stale=false | neverRan=false
- e45b68d8-1d65-474e-90aa-504feabe91d3 | X Reply Monitor | status=error | consecutiveErrors=3 | stale=false | neverRan=false
- chat-task-extractor | Chat History Task Extractor (3h) | status=error | consecutiveErrors=7 | stale=false | neverRan=false
- db5ad133-5e9d-451d-bdf8-9ea6adb3b625 | Backup integrity drill (every 6h) | status=error | consecutiveErrors=4 | stale=false | neverRan=false
- 0bd7e1e3-7259-4252-8640-4c8ce91d1451 | meeting:poll-business-hours | status=error | consecutiveErrors=14 | stale=false | neverRan=false
## Platform Signals (Warnings)
- ⚠️ delivery recovery budget exceeded across 1 runs (warn >= 1); log lines=3
- ⚠️ telegram chat_not_found 1 times (warn >= 1)
- ⚠️ embedded API rate-limit sustained 46 unique minutes (warn >= 10); total lines=66

## Auto-Remediation
