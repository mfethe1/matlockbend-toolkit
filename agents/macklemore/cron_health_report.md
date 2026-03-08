# Cron Health Check — 2026-03-08 06:02

## Summary
- parser_mode: jobs.json
- jobs_enabled: 39
- jobs_running_now: 1
- jobs_with_issues: 0
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 103093
- p95_last_duration_ms: 257886
- slow_jobs_over_60s: 20
- max_slow_job_ms: 588937
## Slow Job Breakdown (>60s, top 10)
- 588s  rareagent.work Content Refresh (Every 3 Days)
- 257s  Rosie: AI News Scraper (2x daily) → rareagent.work
- 248s  Customer Feedback Cycle — All Projects (Wed 2 PM)
- 242s  Daily Agent Research & Consensus (Firecrawl)
- 166s  Macklemore Hourly Self-Improvement
- 155s  BB Review Day 1 — Trade/Construction Expert (Monday)
- 145s  BB Review Day 3 — UX/Design Review (Wednesday)
- 134s  48h Doc Comparison & Drift Report
- 131s  Lenny Fumemory Sync Run
- 127s  Macklemore Pulse (:00)
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 457
- gateway_embedded_api_rate_limit_unique_minutes(window): 51
- node_gateway_etimedout(window): 0
- llm_profile_failover(window): 1
- llm_failover_errors(window): 2
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 0
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 0
- gateway_telegram_chat_not_found(window): 0
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 3
- platform_signal_warnings: 1
🛑 Cron jobs healthy, but platform signals show hard failures
## Platform Signals Requiring Attention
- ⚠️ embedded API rate-limit sustained 51 unique minutes (> 50); total lines=457
- ⚠️ FailoverError (LLM request timed out) 2x in window
- ⚠️ OAuth token refresh FAILED for openai-codex (150x in window) — re-auth required
## Platform Signals (Warnings)
- ⚠️ LLM profile failover 1x in window (warn: Anthropic account slowness)

## Auto-Remediation
- ℹ️ Skipped gateway restart for embedded API rate-limit sustained (cooldown active, 3335s elapsed < 3600s, signal=51)
