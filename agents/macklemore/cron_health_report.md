# Cron Health Check — 2026-03-11 00:03

## Summary
- parser_mode: jobs.json
- jobs_enabled: 34
- jobs_running_now: 1
- jobs_with_issues: 2
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- oauth_failover_model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 260061
- p95_last_duration_ms: 899993
- slow_jobs_over_60s: 21
- max_slow_job_ms: 3600176
## Slow Job Breakdown (>60s, top 10)
- 3600s  PM Review — BuildBid (Weekly Monday 10 AM)
- 899s  Macklemore Hourly Self-Improvement
- 899s  Tier3 Weekly End-to-End Messaging Tests
- 250s  BuildBid Daily Pressure Test
- 248s  Customer Feedback Cycle — All Projects (Wed 2 PM)
- 240s  Rosie: AI News Scraper (2x daily) → rareagent.work
- 235s  Rosie Hourly Self-Improvement
- 235s  Model Leaderboard Updater (Weekly)
- 200s  Lenny Fumemory Sync Run
- 169s  rareagent.work Content Refresh (Every 3 Days)
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 542
- gateway_embedded_api_rate_limit_unique_minutes(window): 52
- node_gateway_etimedout(window): 10
- llm_profile_failover(window): 11
- llm_failover_errors(window): 16
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 0
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 0
- gateway_telegram_chat_not_found(window): 0
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 3
- platform_signal_warnings: 1
## Issues
- ca106b60-5335-4116-b729-35ba1ff976e0 | Tier3 Weekly End-to-End Messaging Tests | status=error | consecutiveErrors=5 | stale=false | neverRan=false
- fd863934-8d5d-4949-a824-635587d90d7b | PM Review — BuildBid (Weekly Monday 10 AM) | status=error | consecutiveErrors=6 | stale=false | neverRan=false
## Platform Signals Requiring Attention
- ⚠️ embedded API rate-limit sustained 52 unique minutes (> 50); total lines=542
- ⚠️ LLM profile failover 11x in window (Anthropic accounts timing out; check API status)
- ⚠️ FailoverError (LLM request timed out) 16x in window
## Platform Signals (Warnings)
- ⚠️ node host gateway ETIMEDOUT events 10 (warn >= 10)

## Auto-Remediation
- ℹ️ Skipped gateway restart for embedded API rate-limit sustained (cooldown active, 3380s elapsed < 3600s, signal=52)
