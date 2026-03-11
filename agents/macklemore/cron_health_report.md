# Cron Health Check — 2026-03-11 07:07

## Summary
- parser_mode: jobs.json
- jobs_enabled: 34
- jobs_running_now: 11
- jobs_with_issues: 8
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- oauth_failover_model_autofixes_applied: 1
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 409512
- p95_last_duration_ms: 3600042
- slow_jobs_over_60s: 24
- max_slow_job_ms: 3600091
## Slow Job Breakdown (>60s, top 10)
- 3600s  Tier3 Weekly End-to-End Messaging Tests
- 3600s  PM Review — BuildBid (Weekly Monday 10 AM)
- 900s  JiraFlow Hourly Synthetics (Lenny)
- 600s  Macklemore Edrive Sync
- 600s  memu watchdog
- 600s  logging:nightly-ingest
- 300s  fumemory log ingest (nightly)
- 300s  prompt-stacks:nightly-sync-review
- 250s  BuildBid Daily Pressure Test
- 248s  Customer Feedback Cycle — All Projects (Wed 2 PM)
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 99
- gateway_embedded_api_rate_limit_unique_minutes(window): 12
- node_gateway_etimedout(window): 10
- llm_profile_failover(window): 3
- llm_failover_errors(window): 2
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 0
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 0
- gateway_telegram_chat_not_found(window): 0
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 2
- platform_signal_warnings: 2
## Issues
- 345e7c39-f313-4698-b0f6-b25c4eeb0edb | memu watchdog | status=error | consecutiveErrors=4 | stale=false | neverRan=false
- ca106b60-5335-4116-b729-35ba1ff976e0 | Tier3 Weekly End-to-End Messaging Tests | status=error | consecutiveErrors=7 | stale=false | neverRan=false
- 8cf5a895-e5be-45bc-a7f1-e42e00cd8625 | prompt-stacks:nightly-sync-review | status=error | consecutiveErrors=2 | stale=false | neverRan=false
- 0cd9558b-45a7-4ae3-81df-e06cffac3d46 | logging:nightly-ingest | status=error | consecutiveErrors=2 | stale=false | neverRan=false
- 5e27b6d7-aae3-44d1-9ab0-b59ba65db451 | logging:daily-rotation | status=error | consecutiveErrors=3 | stale=false | neverRan=false
- 74c717d7-056c-450c-b577-6fe3d60f0ae6 | fumemory log ingest (nightly) | status=error | consecutiveErrors=2 | stale=false | neverRan=false
- ebdbfc4a-45a2-4871-b579-dd8f26495679 | Macklemore Edrive Sync | status=error | consecutiveErrors=4 | stale=false | neverRan=false
- fd863934-8d5d-4949-a824-635587d90d7b | PM Review — BuildBid (Weekly Monday 10 AM) | status=error | consecutiveErrors=9 | stale=false | neverRan=false
## Platform Signals Requiring Attention
- ⚠️ LLM profile failover 3x in window (Anthropic accounts timing out; check API status)
- ⚠️ FailoverError (LLM request timed out) 2x in window
## Platform Signals (Warnings)
- ⚠️ embedded API rate-limit sustained 12 unique minutes (warn >= 10); total lines=99
- ⚠️ node host gateway ETIMEDOUT events 10 (warn >= 10)
## Auto-Fixes Applied
- oauth-failover-model | 4f221ef9-2e3d-41a6-9b1b-d1222f5691f8 | Macklemore Hourly Self-Improvement | openai-codex/gpt-5.4 -> anthropic/claude-sonnet-4-6
