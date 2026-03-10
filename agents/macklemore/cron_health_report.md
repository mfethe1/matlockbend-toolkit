# Cron Health Check — 2026-03-10 13:20

## Summary
- parser_mode: jobs.json
- jobs_enabled: 38
- jobs_running_now: 3
- jobs_with_issues: 5
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- oauth_failover_model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 192722
- p95_last_duration_ms: 600012
- slow_jobs_over_60s: 27
- max_slow_job_ms: 680304
## Slow Job Breakdown (>60s, top 10)
- 680s  Rosie: AI News Scraper (2x daily) → rareagent.work
- 600s  48h Doc Comparison & Drift Report
- 600s  PM Review — BuildBid (Weekly Monday 10 AM)
- 600s  Macklemore Pulse (:00)
- 376s  Macklemore Hourly Self-Improvement
- 302s  Lenny Fumemory Sync Run
- 300s  Daily Innovation Scout Council
- 300s  memory:weekly-synthesis
- 300s  Tier3 Weekly End-to-End Messaging Tests
- 287s  Macklemore Edrive Sync
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 585
- gateway_embedded_api_rate_limit_unique_minutes(window): 46
- node_gateway_etimedout(window): 10
- llm_profile_failover(window): 3
- llm_failover_errors(window): 6
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 0
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 0
- gateway_telegram_chat_not_found(window): 0
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 2
- platform_signal_warnings: 2
## Issues
- 42fdf2df-35b4-4132-8602-29cd1358c247 | Daily Innovation Scout Council | status=error | consecutiveErrors=10 | stale=false | neverRan=false
- ca106b60-5335-4116-b729-35ba1ff976e0 | Tier3 Weekly End-to-End Messaging Tests | status=error | consecutiveErrors=2 | stale=false | neverRan=false
- d6d1dec0-74e4-4495-9254-b700122aad06 | memory:weekly-synthesis | status=error | consecutiveErrors=4 | stale=false | neverRan=false
- fd863934-8d5d-4949-a824-635587d90d7b | PM Review — BuildBid (Weekly Monday 10 AM) | status=error | consecutiveErrors=2 | stale=false | neverRan=false
- d52fd5bb-ceef-4df9-a27c-cd485ad4d2c5 | 48h Doc Comparison & Drift Report | status=error | consecutiveErrors=7 | stale=false | neverRan=false
## Platform Signals Requiring Attention
- ⚠️ LLM profile failover 3x in window (Anthropic accounts timing out; check API status)
- ⚠️ FailoverError (LLM request timed out) 6x in window
## Platform Signals (Warnings)
- ⚠️ embedded API rate-limit sustained 46 unique minutes (warn >= 10); total lines=585
- ⚠️ node host gateway ETIMEDOUT events 10 (warn >= 10)

## Auto-Remediation
- ℹ️ Skipped gateway restart for embedded API rate-limit sustained (cooldown active, 3439s elapsed < 3600s, signal=46)
