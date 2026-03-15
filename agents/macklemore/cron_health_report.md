# Cron Health Check — 2026-03-15 07:05

## Summary
- parser_mode: jobs.json
- jobs_enabled: 35
- jobs_running_now: 1
- jobs_with_issues: 0
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- oauth_failover_model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 92057
- p95_last_duration_ms: 314893
- slow_jobs_over_60s: 15
- max_slow_job_ms: 583436
## Slow Job Breakdown (>60s, top 10)
- 583s  rareagent.work Content Refresh (Every 3 Days)
- 314s  Rare Agent Work stale PR / merge-health watcher
- 309s  PM Review — BuildBid (Weekly Monday 10 AM)
- 243s  Tier2 Weekly Live LLM Tests
- 235s  Model Leaderboard Updater (Weekly)
- 215s  Customer Feedback Cycle — All Projects (Wed 2 PM)
- 194s  AgenticEdge Weekly Digest
- 176s  JiraFlow Hourly Synthetics (Lenny)
- 134s  BuildBid Daily Pressure Test
- 99s  BB Review Day 3 — UX/Design Review (Wednesday)
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 18
- gateway_embedded_api_rate_limit_unique_minutes(window): 6
- node_gateway_etimedout(window): 10
- llm_profile_failover(window): 0
- llm_failover_errors(window): 0
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 0
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 0
- gateway_telegram_chat_not_found(window): 2
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 0
- platform_signal_warnings: 2
## Top chat_not_found targets
- -1002381931352: 1
🟡 Cron jobs healthy, but platform is degraded (warning-level signals)
## Platform Signals (Warnings)
- ⚠️ telegram chat_not_found 2 times (warn >= 1)
- ⚠️ node host gateway ETIMEDOUT events 10 (warn >= 10)
