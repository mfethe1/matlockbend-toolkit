# Cron Health Check — 2026-03-12 21:07

## Summary
- parser_mode: jobs.json
- jobs_enabled: 35
- jobs_running_now: 1
- jobs_with_issues: 0
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- oauth_failover_model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 136587
- p95_last_duration_ms: 380363
- slow_jobs_over_60s: 25
- max_slow_job_ms: 430472
## Slow Job Breakdown (>60s, top 10)
- 430s  prompt-stacks:nightly-sync-review
- 380s  Lenny Fumemory Sync Run
- 309s  PM Review — BuildBid (Weekly Monday 10 AM)
- 306s  logging:daily-rotation
- 243s  Tier2 Weekly Live LLM Tests
- 235s  Model Leaderboard Updater (Weekly)
- 230s  Macklemore Hourly Self-Improvement
- 215s  Customer Feedback Cycle — All Projects (Wed 2 PM)
- 200s  BuildBid Daily Pressure Test
- 170s  Trading: EOD Paper P&L Review
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 409
- gateway_embedded_api_rate_limit_unique_minutes(window): 39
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
- platform_signal_warnings: 2
🟡 Cron jobs healthy, but platform is degraded (warning-level signals)
## Platform Signals (Warnings)
- ⚠️ embedded API rate-limit sustained 39 unique minutes (warn >= 10); total lines=409
- ⚠️ node host gateway ETIMEDOUT events 10 (warn >= 10)

## Auto-Remediation
- ℹ️ Skipped gateway restart for embedded API rate-limit sustained (cooldown active, 3549s elapsed < 3600s, signal=39)
