# Cron Health Check — 2026-02-26 08:10

## Summary
- parser_mode: jobs.json
- jobs_enabled: 48
- jobs_running_now: 0
- jobs_with_issues: 17
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 41
- gateway_embedded_api_rate_limit_unique_minutes(window): 12
- node_gateway_etimedout(window): 0
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 4
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 1
- gateway_telegram_chat_not_found(window): 0
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 0
- platform_signal_warnings: 2
## Delivery-budget-exceeded samples (no run id in log line)
- 2026-02-26T11:01:48.024Z [delivery-recovery] Recovery time budget exceeded — 8 entries deferred to next restart
- 2026-02-26T12:36:29.506Z [delivery-recovery] Recovery time budget exceeded — 8 entries deferred to next restart
- 2026-02-26T12:55:59.488Z [delivery-recovery] Recovery time budget exceeded — 8 entries deferred to next restart
## Issues
- 947b5fa8-7cf3-46bb-8eba-b38b1e619c8d | Winnie Hourly Self-Improvement | status=error | consecutiveErrors=9 | stale=false | neverRan=false
- 9fea161a-d61d-4a1a-aa64-1ba7edd3f3c7 | Rosie Hourly Self-Improvement | status=error | consecutiveErrors=9 | stale=false | neverRan=false
- 4d33dfc4-d5db-4447-9afe-4afd169038db | Macklemore Continuous Improvement (1,4,7...) | status=error | consecutiveErrors=3 | stale=false | neverRan=false
- 18f800b5-c950-41e9-9f4f-53a3537d098d | memu-adoption-monitor | status=error | consecutiveErrors=13 | stale=false | neverRan=false
- 4f221ef9-2e3d-41a6-9b1b-d1222f5691f8 | Macklemore Hourly Self-Improvement | status=error | consecutiveErrors=8 | stale=false | neverRan=false
- chat-task-extractor | Chat History Task Extractor (3h) | status=error | consecutiveErrors=3 | stale=false | neverRan=false
- df142ef6-dba0-4829-b44d-ecb11eb7697a | Lenny Hourly Self-Improvement | status=error | consecutiveErrors=8 | stale=false | neverRan=false
- 345e7c39-f313-4698-b0f6-b25c4eeb0edb | memu watchdog | status=error | consecutiveErrors=11 | stale=false | neverRan=false
- 4f833df5-eefc-4065-8eb9-6f24b5af6d57 | Shared-state rollout update (every 2h) | status=error | consecutiveErrors=5 | stale=false | neverRan=false
- c18ff979-7a33-4e73-8788-6fc6e1a3154d | BuildBid backlog hourly subagent dispatcher | status=error | consecutiveErrors=9 | stale=false | neverRan=false
- 1f24e873-5159-4860-ade1-5dfcd927e0e5 | BuildBid 4h break-first QA + evidence | status=error | consecutiveErrors=2 | stale=false | neverRan=false
- c8532140-1601-434d-a8c3-b1ab8faeaceb | BuildBid 2h backlog pull + subagent fanout | status=error | consecutiveErrors=4 | stale=false | neverRan=false
- de67ad5e-5699-43a3-9020-b75cba4c9a20 | Workspace encrypted backup (hourly) | status=error | consecutiveErrors=9 | stale=false | neverRan=false
- fecff1bc-cf7a-47a3-9867-2af7c03ed61a | Workspace git sync (hourly) | status=error | consecutiveErrors=9 | stale=false | neverRan=false
- db5ad133-5e9d-451d-bdf8-9ea6adb3b625 | Backup integrity drill (every 6h) | status=error | consecutiveErrors=2 | stale=false | neverRan=false
- 0bd7e1e3-7259-4252-8640-4c8ce91d1451 | meeting:poll-business-hours | status=error | consecutiveErrors=5 | stale=false | neverRan=false
- 48c1cb11-4d3c-41d0-bf70-99dac262b2f0 | memory:heartbeat-state-guard | status=error | consecutiveErrors=11 | stale=false | neverRan=false
## Platform Signals (Warnings)
- ⚠️ delivery recovery budget exceeded across 1 runs (warn >= 1); log lines=4
- ⚠️ embedded API rate-limit sustained 12 unique minutes (warn >= 10); total lines=41

## Auto-Remediation
- ℹ️ Skipped gateway restart for delivery recovery budget signal (cooldown active, 5s elapsed < 3600s, signal=1)
