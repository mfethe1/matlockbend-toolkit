# Cron Health Check — 2026-03-10 09:14

## Summary
- parser_mode: jobs.json
- jobs_enabled: 38
- jobs_running_now: 5
- jobs_with_issues: 16
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- oauth_failover_model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 212469
- p95_last_duration_ms: 900024
- slow_jobs_over_60s: 24
- max_slow_job_ms: 1200033
## Slow Job Breakdown (>60s, top 10)
- 1200s  Winnie Hourly Self-Improvement
- 900s  Daily Innovation Scout Council
- 588s  rareagent.work Content Refresh (Every 3 Days)
- 420s  48h Doc Comparison & Drift Report
- 365s  PM Review — BuildBid (Weekly Monday 10 AM)
- 363s  Macklemore Hourly Self-Improvement
- 300s  memory:weekly-synthesis
- 300s  JiraFlow Hourly Synthetics (Lenny)
- 300s  Tier3 Weekly End-to-End Messaging Tests
- 284s  Rosie: AI News Scraper (2x daily) → rareagent.work
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 148
- gateway_embedded_api_rate_limit_unique_minutes(window): 11
- node_gateway_etimedout(window): 0
- llm_profile_failover(window): 0
- llm_failover_errors(window): 0
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 0
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 0
- gateway_telegram_chat_not_found(window): 0
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 0
- platform_signal_warnings: 1
## Issues
- 947b5fa8-7cf3-46bb-8eba-b38b1e619c8d | Winnie Hourly Self-Improvement | status=error | consecutiveErrors=1 | stale=true | neverRan=false
- 9fea161a-d61d-4a1a-aa64-1ba7edd3f3c7 | Rosie Hourly Self-Improvement | status=ok | consecutiveErrors=0 | stale=true | neverRan=false
- 345e7c39-f313-4698-b0f6-b25c4eeb0edb | memu watchdog | status=ok | consecutiveErrors=0 | stale=true | neverRan=false
- 42fdf2df-35b4-4132-8602-29cd1358c247 | Daily Innovation Scout Council | status=error | consecutiveErrors=9 | stale=false | neverRan=false
- 8cf5a895-e5be-45bc-a7f1-e42e00cd8625 | prompt-stacks:nightly-sync-review | status=ok | consecutiveErrors=0 | stale=true | neverRan=false
- 9e1affda-5cb2-4b64-8c42-98b309b8a572 | health:morning-pipeline | status=ok | consecutiveErrors=0 | stale=true | neverRan=false
- 0cd9558b-45a7-4ae3-81df-e06cffac3d46 | logging:nightly-ingest | status=ok | consecutiveErrors=0 | stale=true | neverRan=false
- 5e27b6d7-aae3-44d1-9ab0-b59ba65db451 | logging:daily-rotation | status=ok | consecutiveErrors=0 | stale=true | neverRan=false
- 74c717d7-056c-450c-b577-6fe3d60f0ae6 | fumemory log ingest (nightly) | status=ok | consecutiveErrors=0 | stale=true | neverRan=false
- d6d1dec0-74e4-4495-9254-b700122aad06 | memory:weekly-synthesis | status=error | consecutiveErrors=3 | stale=false | neverRan=false
- a438b386-aea0-47d4-ae85-5c9d73a152dd | Lenny Fumemory Sync Run | status=ok | consecutiveErrors=0 | stale=true | neverRan=false
- d52fd5bb-ceef-4df9-a27c-cd485ad4d2c5 | 48h Doc Comparison & Drift Report | status=error | consecutiveErrors=5 | stale=false | neverRan=false
- 59e73a31-b78e-44f2-b825-f740d65b4f05 | Trading: EOD Paper P&L Review | status=ok | consecutiveErrors=0 | stale=true | neverRan=false
- 349915c2-9c10-4091-9cb3-cc2d98d3a48a | JiraFlow Hourly Synthetics (Lenny) | status=error | consecutiveErrors=1 | stale=true | neverRan=false
- 0159b5d7-5149-45f7-87f6-e906db57e5b6 | Macklemore Daily Config & Memory Backup | status=unknown | consecutiveErrors=0 | stale=true | neverRan=false
- dad2b6ab-f568-4a1d-987f-4a166ef44cc9 | BuildBid Daily Pressure Test | status=ok | consecutiveErrors=0 | stale=true | neverRan=false
## Platform Signals (Warnings)
- ⚠️ embedded API rate-limit sustained 11 unique minutes (warn >= 10); total lines=148
