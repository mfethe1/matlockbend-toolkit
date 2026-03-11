# Cron Health Check — 2026-03-11 10:07

## Summary
- parser_mode: jobs.json
- jobs_enabled: 34
- jobs_running_now: 1
- jobs_with_issues: 6
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- oauth_failover_model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 443471
- p95_last_duration_ms: 3600042
- slow_jobs_over_60s: 24
- max_slow_job_ms: 3600091
## Slow Job Breakdown (>60s, top 10)
- 3600s  Tier3 Weekly End-to-End Messaging Tests
- 3600s  PM Review — BuildBid (Weekly Monday 10 AM)
- 1800s  Winnie Hourly Self-Improvement
- 900s  Rosie: AI News Scraper (2x daily) → rareagent.work
- 600s  logging:nightly-ingest
- 424s  Lenny Fumemory Sync Run
- 420s  logging:daily-rotation
- 300s  health:morning-pipeline
- 300s  prompt-stacks:nightly-sync-review
- 299s  fumemory log ingest (nightly)
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 569
- gateway_embedded_api_rate_limit_unique_minutes(window): 60
- node_gateway_etimedout(window): 10
- llm_profile_failover(window): 30
- llm_failover_errors(window): 30
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 0
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 0
- gateway_telegram_chat_not_found(window): 0
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 3
- platform_signal_warnings: 1
## Issues
- ca106b60-5335-4116-b729-35ba1ff976e0 | Tier3 Weekly End-to-End Messaging Tests | status=error | consecutiveErrors=7 | stale=false | neverRan=false
- 8cf5a895-e5be-45bc-a7f1-e42e00cd8625 | prompt-stacks:nightly-sync-review | status=error | consecutiveErrors=3 | stale=false | neverRan=false
- 0cd9558b-45a7-4ae3-81df-e06cffac3d46 | logging:nightly-ingest | status=error | consecutiveErrors=3 | stale=false | neverRan=false
- 5e27b6d7-aae3-44d1-9ab0-b59ba65db451 | logging:daily-rotation | status=error | consecutiveErrors=4 | stale=false | neverRan=false
- 74c717d7-056c-450c-b577-6fe3d60f0ae6 | fumemory log ingest (nightly) | status=error | consecutiveErrors=3 | stale=false | neverRan=false
- fd863934-8d5d-4949-a824-635587d90d7b | PM Review — BuildBid (Weekly Monday 10 AM) | status=error | consecutiveErrors=9 | stale=false | neverRan=false
## Platform Signals Requiring Attention
- ⚠️ embedded API rate-limit sustained 60 unique minutes (> 50); total lines=569
- ⚠️ LLM profile failover 30x in window (Anthropic accounts timing out; check API status)
- ⚠️ FailoverError (LLM request timed out) 30x in window
## Platform Signals (Warnings)
- ⚠️ node host gateway ETIMEDOUT events 10 (warn >= 10)

## Auto-Remediation
- ℹ️ Skipped gateway restart for embedded API rate-limit sustained (cooldown active, 3537s elapsed < 3600s, signal=60)
