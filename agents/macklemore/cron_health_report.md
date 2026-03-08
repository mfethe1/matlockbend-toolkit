# Cron Health Check — 2026-03-08 00:07

## Summary
- parser_mode: jobs.json
- jobs_enabled: 39
- jobs_running_now: 2
- jobs_with_issues: 0
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 91887
- p95_last_duration_ms: 257886
- slow_jobs_over_60s: 16
- max_slow_job_ms: 588937
## Slow Job Breakdown (>60s, top 10)
- 588s  rareagent.work Content Refresh (Every 3 Days)
- 257s  Rosie: AI News Scraper (2x daily) → rareagent.work
- 248s  Customer Feedback Cycle — All Projects (Wed 2 PM)
- 242s  Daily Agent Research & Consensus (Firecrawl)
- 192s  Macklemore Pulse (:00)
- 155s  BB Review Day 1 — Trade/Construction Expert (Monday)
- 145s  BB Review Day 3 — UX/Design Review (Wednesday)
- 134s  48h Doc Comparison & Drift Report
- 111s  logging:nightly-ingest
- 108s  fumemory log ingest (nightly)
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 99
- gateway_embedded_api_rate_limit_unique_minutes(window): 11
- node_gateway_etimedout(window): 0
- llm_profile_failover(window): 0
- llm_failover_errors(window): 0
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 0
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 0
- gateway_telegram_chat_not_found(window): 0
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 1
- platform_signal_warnings: 1
🛑 Cron jobs healthy, but platform signals show hard failures
## Platform Signals Requiring Attention
- ⚠️ OAuth token refresh FAILED for openai-codex (30x in window) — re-auth required
## Platform Signals (Warnings)
- ⚠️ embedded API rate-limit sustained 11 unique minutes (warn >= 10); total lines=99
