# Cron Health Check — 2026-03-10 15:08

## Summary
- parser_mode: jobs.json
- jobs_enabled: 37
- jobs_running_now: 3
- jobs_with_issues: 5
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- oauth_failover_model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 183559
- p95_last_duration_ms: 600007
- slow_jobs_over_60s: 26
- max_slow_job_ms: 600042
## Slow Job Breakdown (>60s, top 10)
- 600s  PM Review — BuildBid (Weekly Monday 10 AM)
- 600s  48h Doc Comparison & Drift Report
- 600s  JiraFlow Hourly Synthetics (Lenny)
- 308s  Winnie Hourly Self-Improvement
- 301s  Macklemore Hourly Self-Improvement
- 300s  Macklemore Daily Config & Memory Backup
- 300s  memory:weekly-synthesis
- 300s  Tier3 Weekly End-to-End Messaging Tests
- 298s  Macklemore Edrive Sync
- 250s  BuildBid Daily Pressure Test
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 864
- gateway_embedded_api_rate_limit_unique_minutes(window): 73
- node_gateway_etimedout(window): 10
- llm_profile_failover(window): 18
- llm_failover_errors(window): 24
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 0
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 0
- gateway_telegram_chat_not_found(window): 0
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 3
- platform_signal_warnings: 1
## Issues
- ca106b60-5335-4116-b729-35ba1ff976e0 | Tier3 Weekly End-to-End Messaging Tests | status=error | consecutiveErrors=3 | stale=false | neverRan=false
- d6d1dec0-74e4-4495-9254-b700122aad06 | memory:weekly-synthesis | status=error | consecutiveErrors=5 | stale=false | neverRan=false
- fd863934-8d5d-4949-a824-635587d90d7b | PM Review — BuildBid (Weekly Monday 10 AM) | status=error | consecutiveErrors=3 | stale=false | neverRan=false
- d52fd5bb-ceef-4df9-a27c-cd485ad4d2c5 | 48h Doc Comparison & Drift Report | status=error | consecutiveErrors=8 | stale=false | neverRan=false
- 0159b5d7-5149-45f7-87f6-e906db57e5b6 | Macklemore Daily Config & Memory Backup | status=error | consecutiveErrors=3 | stale=false | neverRan=false
## Platform Signals Requiring Attention
- ⚠️ embedded API rate-limit sustained 73 unique minutes (> 50); total lines=864
- ⚠️ LLM profile failover 18x in window (Anthropic accounts timing out; check API status)
- ⚠️ FailoverError (LLM request timed out) 24x in window
## Platform Signals (Warnings)
- ⚠️ node host gateway ETIMEDOUT events 10 (warn >= 10)

## Auto-Remediation
- ℹ️ Skipped gateway restart for embedded API rate-limit sustained (cooldown active, 3405s elapsed < 3600s, signal=73)
