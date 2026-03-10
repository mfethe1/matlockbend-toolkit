# Cron Health Check — 2026-03-10 17:07

## Summary
- parser_mode: jobs.json
- jobs_enabled: 34
- jobs_running_now: 1
- jobs_with_issues: 2
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- oauth_failover_model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 135952
- p95_last_duration_ms: 299988
- slow_jobs_over_60s: 21
- max_slow_job_ms: 600013
## Slow Job Breakdown (>60s, top 10)
- 600s  PM Review — BuildBid (Weekly Monday 10 AM)
- 299s  Tier3 Weekly End-to-End Messaging Tests
- 293s  Macklemore Hourly Self-Improvement
- 261s  Lenny Fumemory Sync Run
- 257s  Rosie Hourly Self-Improvement
- 250s  BuildBid Daily Pressure Test
- 248s  Customer Feedback Cycle — All Projects (Wed 2 PM)
- 240s  Rosie: AI News Scraper (2x daily) → rareagent.work
- 235s  Model Leaderboard Updater (Weekly)
- 169s  rareagent.work Content Refresh (Every 3 Days)
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 414
- gateway_embedded_api_rate_limit_unique_minutes(window): 44
- node_gateway_etimedout(window): 10
- llm_profile_failover(window): 4
- llm_failover_errors(window): 4
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 0
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 0
- gateway_telegram_chat_not_found(window): 0
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 2
- platform_signal_warnings: 2
## Issues
- ca106b60-5335-4116-b729-35ba1ff976e0 | Tier3 Weekly End-to-End Messaging Tests | status=error | consecutiveErrors=4 | stale=false | neverRan=false
- fd863934-8d5d-4949-a824-635587d90d7b | PM Review — BuildBid (Weekly Monday 10 AM) | status=error | consecutiveErrors=4 | stale=false | neverRan=false
## Platform Signals Requiring Attention
- ⚠️ LLM profile failover 4x in window (Anthropic accounts timing out; check API status)
- ⚠️ FailoverError (LLM request timed out) 4x in window
## Platform Signals (Warnings)
- ⚠️ embedded API rate-limit sustained 44 unique minutes (warn >= 10); total lines=414
- ⚠️ node host gateway ETIMEDOUT events 10 (warn >= 10)

## Auto-Remediation
- ℹ️ Skipped gateway restart for embedded API rate-limit sustained (cooldown active, 3127s elapsed < 3600s, signal=44)
