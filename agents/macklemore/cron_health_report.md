# Cron Health Check — 2026-03-09 09:06

## Summary
- parser_mode: jobs.json
- jobs_enabled: 38
- jobs_running_now: 1
- jobs_with_issues: 2
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- oauth_failover_model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 123203
- p95_last_duration_ms: 300155
- slow_jobs_over_60s: 20
- max_slow_job_ms: 588937
## Slow Job Breakdown (>60s, top 10)
- 588s  rareagent.work Content Refresh (Every 3 Days)
- 300s  Daily Innovation Scout Council
- 284s  Rosie: AI News Scraper (2x daily) → rareagent.work
- 254s  logging:nightly-ingest
- 248s  Customer Feedback Cycle — All Projects (Wed 2 PM)
- 238s  Lenny Fumemory Sync Run
- 235s  Model Leaderboard Updater (Weekly)
- 227s  Macklemore Hourly Self-Improvement
- 216s  Rosie Hourly Self-Improvement
- 210s  48h Doc Comparison & Drift Report
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 580
- gateway_embedded_api_rate_limit_unique_minutes(window): 58
- node_gateway_etimedout(window): 0
- llm_profile_failover(window): 6
- llm_failover_errors(window): 8
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 0
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 0
- gateway_telegram_chat_not_found(window): 0
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 3
- platform_signal_warnings: 0
## Issues
- 42fdf2df-35b4-4132-8602-29cd1358c247 | Daily Innovation Scout Council | status=error | consecutiveErrors=4 | stale=false | neverRan=false
- d52fd5bb-ceef-4df9-a27c-cd485ad4d2c5 | 48h Doc Comparison & Drift Report | status=error | consecutiveErrors=2 | stale=false | neverRan=false
## Platform Signals Requiring Attention
- ⚠️ embedded API rate-limit sustained 58 unique minutes (> 50); total lines=580
- ⚠️ LLM profile failover 6x in window (Anthropic accounts timing out; check API status)
- ⚠️ FailoverError (LLM request timed out) 8x in window

## Auto-Remediation
- ℹ️ Skipped gateway restart for embedded API rate-limit sustained (cooldown active, 3074s elapsed < 3600s, signal=58)
