# Cron Health Check — 2026-03-13 09:11

## Summary
- parser_mode: jobs.json
- jobs_enabled: 34
- jobs_running_now: 3
- jobs_with_issues: 1
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- oauth_failover_model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 108560
- p95_last_duration_ms: 583436
- slow_jobs_over_60s: 16
- max_slow_job_ms: 744688
## Slow Job Breakdown (>60s, top 10)
- 744s  Macklemore Hourly Self-Improvement
- 583s  rareagent.work Content Refresh (Every 3 Days)
- 309s  PM Review — BuildBid (Weekly Monday 10 AM)
- 243s  Tier2 Weekly Live LLM Tests
- 235s  Model Leaderboard Updater (Weekly)
- 215s  Customer Feedback Cycle — All Projects (Wed 2 PM)
- 170s  Trading: EOD Paper P&L Review
- 128s  Rosie Hourly Self-Improvement
- 121s  Trading: SCOUT Pre-Market Sweep
- 120s  health:morning-pipeline
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 0
- gateway_embedded_api_rate_limit_unique_minutes(window): 0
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
- 9e1affda-5cb2-4b64-8c42-98b309b8a572 | health:morning-pipeline | status=error | consecutiveErrors=2 | stale=false | neverRan=false
## Platform Signals (Warnings)
- ⚠️ node host gateway ETIMEDOUT events 10 (warn >= 10)
