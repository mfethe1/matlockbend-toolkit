# Cron Health Check — 2026-03-14 20:27

## Summary
- parser_mode: jobs.json
- jobs_enabled: 35
- jobs_running_now: 5
- jobs_with_issues: 6
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- oauth_failover_model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 113923
- p95_last_duration_ms: 583436
- slow_jobs_over_60s: 15
- max_slow_job_ms: 900149
## Slow Job Breakdown (>60s, top 10)
- 900s  Macklemore Daily Config & Memory Backup
- 583s  rareagent.work Content Refresh (Every 3 Days)
- 309s  PM Review — BuildBid (Weekly Monday 10 AM)
- 302s  Winnie Hourly Self-Improvement
- 243s  Tier2 Weekly Live LLM Tests
- 235s  Model Leaderboard Updater (Weekly)
- 215s  Customer Feedback Cycle — All Projects (Wed 2 PM)
- 151s  Rosie Hourly Self-Improvement
- 134s  BuildBid Daily Pressure Test
- 115s  AgenticEdge Weekly Digest
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 12
- gateway_embedded_api_rate_limit_unique_minutes(window): 2
- node_gateway_etimedout(window): 10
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
- 9fea161a-d61d-4a1a-aa64-1ba7edd3f3c7 | Rosie Hourly Self-Improvement | status=ok | consecutiveErrors=0 | stale=true | neverRan=false
- 579e812f-ea24-4b70-b529-33438e801965 | Macklemore Pulse (:00) | status=ok | consecutiveErrors=0 | stale=true | neverRan=false
- 85822850-625d-4981-a3b5-9091fac1104e | iOS upstream sync check | status=ok | consecutiveErrors=0 | stale=true | neverRan=false
- 345e7c39-f313-4698-b0f6-b25c4eeb0edb | memu watchdog | status=ok | consecutiveErrors=0 | stale=true | neverRan=false
- ebdbfc4a-45a2-4871-b579-dd8f26495679 | Macklemore Edrive Sync | status=ok | consecutiveErrors=0 | stale=true | neverRan=false
- 0159b5d7-5149-45f7-87f6-e906db57e5b6 | Macklemore Daily Config & Memory Backup | status=error | consecutiveErrors=4 | stale=false | neverRan=false
## Platform Signals (Warnings)
- ⚠️ node host gateway ETIMEDOUT events 10 (warn >= 10)
