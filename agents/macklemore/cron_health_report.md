# Cron Health Check — 2026-03-18 19:06

## Summary
- parser_mode: jobs.json
- jobs_enabled: 36
- jobs_running_now: 1
- jobs_with_issues: 0
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- oauth_failover_model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 83966
- p95_last_duration_ms: 305262
- slow_jobs_over_60s: 14
- max_slow_job_ms: 414414
## Slow Job Breakdown (>60s, top 10)
- 414s  Customer Feedback Cycle — All Projects (Wed 2 PM)
- 305s  Rosie Hourly Self-Improvement
- 294s  Tier2 Weekly Live LLM Tests
- 274s  rareagent.work Content Refresh (Every 3 Days)
- 270s  BB Review Day 2 — Security/Reliability (Tuesday)
- 211s  AgenticEdge Weekly Digest
- 121s  Model Leaderboard Updater (Weekly)
- 120s  BB Review Day 1 — Trade/Construction Expert (Monday)
- 120s  BB Review Day 4 — Tech Lead Synthesis + Go/No-Go (Thursday)
- 117s  BB Review Day 3 — UX/Design Review (Wednesday)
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
🟡 Cron jobs healthy, but platform is degraded (warning-level signals)
## Platform Signals (Warnings)
- ⚠️ node host gateway ETIMEDOUT events 10 (warn >= 10)
