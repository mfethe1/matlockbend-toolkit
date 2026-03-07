# Combined Pulse Report — 2026-03-07 02:06

---
## check_oauth_health

  "checked_at": "2026-03-07T07:06:26.479375Z",
  "alerts": [
    {
      "provider": "openai-codex",
      "failure_count": 40,
      "action": "re-auth required"
    }
  ]
}
---
## pulse_check

## Disk
✅ Root disk at 5%
## Memory
Free pages: 50054
Memory delta vs last run: -82991 pages
## Git
Total uncommitted: 35 (agent-owned: 15)
⚠️  15 agent-owned files uncommitted — auto-commit candidate
## EDrive
✅ EDrive mounted
## Railway
✅ Railway reachable
- Project: issueflow-backend
- Environment: production
- Service: ollama
## Gateway
✅ OpenClaw process running

---
## cron_health_check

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

---
## memu_health_check

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=138ms)
- Latency samples(ms): 133 136 140 141 138
- p95 latency(ms): 141
✅ memU latency within target (<250ms median+p95): median=138ms, p95=141ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)

---
## memory_audit

## Summary
- files_scanned: 147
- expired_tags: 0
- expiring_soon(<=3d): 0
- invalid_expires_tags: 0
- low_confidence_entries: 0
- missing_confidence_candidates: 0
- missing_supersedes_candidates: 0

## Expired Tags
- none

## Expiring Soon (<=3 days)
- none

## Invalid [EXPIRES] Tags
- none

## Low Confidence Entries
- none

## Missing Confidence Tag (Candidates)
- none

## Missing [SUPERSEDES] Tag (Candidates)
- none

---
## cron_retry_autofix

