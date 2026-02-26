# Combined Pulse Report — 2026-02-26 09:04

---
## pulse_check

## Disk
✅ Root disk at 5%
## Memory
Free pages: 340119
Memory delta vs last run: -183267 pages
⚠️  Severe memory drop (>100000 pages since last run)
### Top Memory Processes
- 51904 openclaw-gateway  9.3 2345568
-  2279 opencode          3.9 970272
- 74824 /Applications/Go  2.4 611984
- 70326 opencode          1.7 424384
-   638 /Applications/Go  1.7 435248
- 86733 /Applications/Go  1.6 405136
## Git
Total uncommitted: 7 (agent-owned: 2)
✅ Git clean enough
## EDrive
✅ EDrive mounted
## Railway
✅ Railway reachable
- Project: issueflow-backend
- Environment: production
- Service: None
## Gateway
✅ OpenClaw process running

---
## cron_health_check

## Summary
- parser_mode: jobs.json
- jobs_enabled: 48
- jobs_running_now: 1
- jobs_with_issues: 15
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 72
- gateway_embedded_api_rate_limit_unique_minutes(window): 29
- node_gateway_etimedout(window): 0
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 3
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 1
- gateway_telegram_chat_not_found(window): 0
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 0
- platform_signal_warnings: 2
## Delivery-budget-exceeded samples (no run id in log line)
- 2026-02-26T12:36:29.506Z [delivery-recovery] Recovery time budget exceeded — 8 entries deferred to next restart
- 2026-02-26T12:55:59.488Z [delivery-recovery] Recovery time budget exceeded — 8 entries deferred to next restart
- 2026-02-26T13:10:08.287Z [delivery-recovery] Recovery time budget exceeded — 8 entries deferred to next restart
## Issues
- 947b5fa8-7cf3-46bb-8eba-b38b1e619c8d | Winnie Hourly Self-Improvement | status=error | consecutiveErrors=10 | stale=false | neverRan=false
- 9fea161a-d61d-4a1a-aa64-1ba7edd3f3c7 | Rosie Hourly Self-Improvement | status=error | consecutiveErrors=10 | stale=false | neverRan=false
- 4d33dfc4-d5db-4447-9afe-4afd169038db | Macklemore Continuous Improvement (1,4,7...) | status=error | consecutiveErrors=3 | stale=false | neverRan=false
- 18f800b5-c950-41e9-9f4f-53a3537d098d | memu-adoption-monitor | status=error | consecutiveErrors=14 | stale=false | neverRan=false
- 8eed9438-bc9f-4f91-bd26-e06ee5ff3757 | Memory System R&D Rotation (6h) | status=error | consecutiveErrors=2 | stale=false | neverRan=false
- 4f221ef9-2e3d-41a6-9b1b-d1222f5691f8 | Macklemore Hourly Self-Improvement | status=error | consecutiveErrors=8 | stale=false | neverRan=false
- chat-task-extractor | Chat History Task Extractor (3h) | status=error | consecutiveErrors=3 | stale=false | neverRan=false
- df142ef6-dba0-4829-b44d-ecb11eb7697a | Lenny Hourly Self-Improvement | status=error | consecutiveErrors=9 | stale=false | neverRan=false
- 4f833df5-eefc-4065-8eb9-6f24b5af6d57 | Shared-state rollout update (every 2h) | status=error | consecutiveErrors=5 | stale=false | neverRan=false
- c18ff979-7a33-4e73-8788-6fc6e1a3154d | BuildBid backlog hourly subagent dispatcher | status=error | consecutiveErrors=9 | stale=false | neverRan=false
- c8532140-1601-434d-a8c3-b1ab8faeaceb | BuildBid 2h backlog pull + subagent fanout | status=error | consecutiveErrors=5 | stale=false | neverRan=false
- de67ad5e-5699-43a3-9020-b75cba4c9a20 | Workspace encrypted backup (hourly) | status=error | consecutiveErrors=9 | stale=false | neverRan=false
- db5ad133-5e9d-451d-bdf8-9ea6adb3b625 | Backup integrity drill (every 6h) | status=error | consecutiveErrors=2 | stale=false | neverRan=false
- 0bd7e1e3-7259-4252-8640-4c8ce91d1451 | meeting:poll-business-hours | status=error | consecutiveErrors=6 | stale=false | neverRan=false
- 48c1cb11-4d3c-41d0-bf70-99dac262b2f0 | memory:heartbeat-state-guard | status=error | consecutiveErrors=12 | stale=false | neverRan=false
## Platform Signals (Warnings)
- ⚠️ delivery recovery budget exceeded across 1 runs (warn >= 1); log lines=3
- ⚠️ embedded API rate-limit sustained 29 unique minutes (warn >= 10); total lines=72

## Auto-Remediation
- ℹ️ Skipped gateway restart for delivery recovery budget signal (cooldown active, 3294s elapsed < 3600s, signal=1)

---
## memu_health_check

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=162ms)
- Latency samples(ms): 205 175 162 162 147
- p95 latency(ms): 205
✅ memU latency within target (<250ms median+p95): median=162ms, p95=205ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)

---
## memory_audit

## Summary
- files_scanned: 40
- expired_tags: 0
- expiring_soon(<=3d): 0
- invalid_expires_tags: 0
- low_confidence_entries: 0
- missing_confidence_candidates: 0
- missing_supersedes_candidates: 0

## Expired Tags
- none

## Expiring Soon (<=3 days)
- none

## Invalid [EXPIRES] Tags
- none

## Low Confidence Entries
- none

## Missing Confidence Tag (Candidates)
- none

## Missing [SUPERSEDES] Tag (Candidates)
- none

---
✅ Summary: all diagnostic scripts passed
_Generated by run_all.sh_
