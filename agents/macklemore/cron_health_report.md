# Cron Health Check — 2026-03-15 14:05

## Summary
- parser_mode: jobs.json
- jobs_enabled: 35
- jobs_running_now: 1
- jobs_with_issues: 0
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- oauth_failover_model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 77760
- p95_last_duration_ms: 309799
- slow_jobs_over_60s: 12
- max_slow_job_ms: 583436
## Slow Job Breakdown (>60s, top 10)
- 583s  rareagent.work Content Refresh (Every 3 Days)
- 309s  PM Review — BuildBid (Weekly Monday 10 AM)
- 243s  Tier2 Weekly Live LLM Tests
- 235s  Model Leaderboard Updater (Weekly)
- 215s  Customer Feedback Cycle — All Projects (Wed 2 PM)
- 194s  AgenticEdge Weekly Digest
- 111s  Rosie Hourly Self-Improvement
- 99s  BB Review Day 3 — UX/Design Review (Wednesday)
- 93s  BuildBid Daily Pressure Test
- 84s  BB Review Day 4 — Tech Lead Synthesis + Go/No-Go (Thursday)
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 48
- gateway_embedded_api_rate_limit_unique_minutes(window): 14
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
- ⚠️ embedded API rate-limit sustained 14 unique minutes (warn >= 10); total lines=48
- ⚠️ node host gateway ETIMEDOUT events 10 (warn >= 10)
