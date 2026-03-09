# Cron Health Check — 2026-03-09 11:08

## Summary
- parser_mode: jobs.json
- jobs_enabled: 38
- jobs_running_now: 2
- jobs_with_issues: 3
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- oauth_failover_model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 200386
- p95_last_duration_ms: 600026
- slow_jobs_over_60s: 25
- max_slow_job_ms: 900012
## Slow Job Breakdown (>60s, top 10)
- 900s  Daily Innovation Scout Council
- 600s  Lenny Fumemory Sync Run
- 600s  Macklemore Edrive Sync
- 588s  rareagent.work Content Refresh (Every 3 Days)
- 420s  48h Doc Comparison & Drift Report
- 365s  PM Review — BuildBid (Weekly Monday 10 AM)
- 300s  memory:weekly-synthesis
- 300s  Tier3 Weekly End-to-End Messaging Tests
- 284s  Rosie: AI News Scraper (2x daily) → rareagent.work
- 254s  logging:nightly-ingest
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 584
- gateway_embedded_api_rate_limit_unique_minutes(window): 54
- node_gateway_etimedout(window): 0
- llm_profile_failover(window): 27
- llm_failover_errors(window): 30
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 0
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 0
- gateway_telegram_chat_not_found(window): 5
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 3
- platform_signal_warnings: 1
## Top chat_not_found targets
- -1002381931352: 2
## Issues
- 42fdf2df-35b4-4132-8602-29cd1358c247 | Daily Innovation Scout Council | status=error | consecutiveErrors=8 | stale=false | neverRan=false
- d6d1dec0-74e4-4495-9254-b700122aad06 | memory:weekly-synthesis | status=error | consecutiveErrors=2 | stale=false | neverRan=false
- d52fd5bb-ceef-4df9-a27c-cd485ad4d2c5 | 48h Doc Comparison & Drift Report | status=error | consecutiveErrors=4 | stale=false | neverRan=false
## Platform Signals Requiring Attention
- ⚠️ embedded API rate-limit sustained 54 unique minutes (> 50); total lines=584
- ⚠️ LLM profile failover 27x in window (Anthropic accounts timing out; check API status)
- ⚠️ FailoverError (LLM request timed out) 30x in window
## Platform Signals (Warnings)
- ⚠️ telegram chat_not_found 5 times (warn >= 1)

## Auto-Remediation
- ℹ️ Skipped gateway restart for embedded API rate-limit sustained (cooldown active, 3219s elapsed < 3600s, signal=54)
