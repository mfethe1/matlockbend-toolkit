# Cron Health Check — 2026-03-07 02:06

## Summary
- parser_mode: jobs.json
- jobs_enabled: 39
- jobs_running_now: 1
- jobs_with_issues: 1
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 85006
- p95_last_duration_ms: 248432
- slow_jobs_over_60s: 19
- max_slow_job_ms: 280333
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 422
- gateway_embedded_api_rate_limit_unique_minutes(window): 48
- node_gateway_etimedout(window): 0
- llm_profile_failover(window): 2
- llm_failover_errors(window): 0
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 0
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 0
- gateway_telegram_chat_not_found(window): 0
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 1
- platform_signal_warnings: 2
## Issues
- 1bf01284-747a-4ce8-9066-3e048fc7ceba | memU sleep-time consolidation | status=error | consecutiveErrors=2 | stale=false | neverRan=false
## Platform Signals Requiring Attention
- ⚠️ OAuth token refresh FAILED for openai-codex (138x in window) — re-auth required
## Platform Signals (Warnings)
- ⚠️ embedded API rate-limit sustained 48 unique minutes (warn >= 10); total lines=422
- ⚠️ LLM profile failover 2x in window (warn: Anthropic account slowness)

## Auto-Remediation
- ℹ️ Skipped gateway restart for embedded API rate-limit sustained (cooldown active, 3563s elapsed < 3600s, signal=48)
