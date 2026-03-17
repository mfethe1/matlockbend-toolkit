# Cron Health Check — 2026-03-17 15:07

## Summary
- parser_mode: jobs.json
- jobs_enabled: 35
- jobs_running_now: 2
- jobs_with_issues: 0
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- oauth_failover_model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 100679
- p95_last_duration_ms: 294859
- slow_jobs_over_60s: 19
- max_slow_job_ms: 304627
## Slow Job Breakdown (>60s, top 10)
- 304s  Macklemore Hourly Self-Improvement
- 294s  Tier2 Weekly Live LLM Tests
- 274s  rareagent.work Content Refresh (Every 3 Days)
- 270s  BB Review Day 2 — Security/Reliability (Tuesday)
- 232s  Rosie Hourly Self-Improvement
- 215s  Customer Feedback Cycle — All Projects (Wed 2 PM)
- 211s  AgenticEdge Weekly Digest
- 208s  Macklemore Pulse (:00)
- 134s  finance:export-reminder
- 121s  Model Leaderboard Updater (Weekly)
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 406
- gateway_embedded_api_rate_limit_unique_minutes(window): 51
- node_gateway_etimedout(window): 10
- llm_profile_failover(window): 5
- llm_failover_errors(window): 6
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 0
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 0
- gateway_telegram_chat_not_found(window): 0
- gateway_telegram_chat_not_found_legacy_alias(window): 1
- platform_signal_issues: 3
- platform_signal_warnings: 1
🛑 Cron jobs healthy, but platform signals show hard failures
## Platform Signals Requiring Attention
- ⚠️ embedded API rate-limit sustained 51 unique minutes (> 50); total lines=406
- ⚠️ LLM profile failover 5x in window (Anthropic accounts timing out; check API status)
- ⚠️ FailoverError (LLM request timed out) 6x in window
## Platform Signals (Warnings)
- ⚠️ node host gateway ETIMEDOUT events 10 (warn >= 10)

## Auto-Remediation
- ℹ️ Skipped gateway restart for embedded API rate-limit sustained (cooldown active, 3223s elapsed < 3600s, signal=51)
