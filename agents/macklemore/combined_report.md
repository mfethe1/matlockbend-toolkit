# Combined Pulse Report — 2026-03-12 05:07

---
## check_oauth_health

  "checked_at": "2026-03-12T09:07:05.718625+00:00",
  "alerts": [
    {
      "provider": "openai-codex",
      "source": "token_expiry",
      "action": "refresh soon",
      "detail": "expires in 6d"
    },
    {
      "provider": "google-antigravity",
      "source": "token_expiry",
      "action": "re-auth required",
      "detail": "EXPIRED 13d ago"
    },
    {
      "provider": "google-gemini-cli",
      "source": "token_expiry",
      "action": "re-auth required",
      "detail": "EXPIRED 13d ago"
    }
  ]
}
---
## pulse_check

## Disk
✅ Root disk at 6%
## Memory
Free pages: 53466
Memory delta vs last run: -520 pages
## Git
Total uncommitted: 214 (agent-owned: 6)
⚠️  6 agent-owned files uncommitted — auto-commit candidate
## EDrive
✅ EDrive mounted
## Railway
✅ Railway reachable
- Project: issueflow-backend
- Environment: production
- Service: frontend
## Gateway
✅ OpenClaw process running

---
## cron_health_check

## Summary
- parser_mode: jobs.json
- jobs_enabled: 35
- jobs_running_now: 1
- jobs_with_issues: 5
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- oauth_failover_model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 363969
- p95_last_duration_ms: 3600042
- slow_jobs_over_60s: 24
- max_slow_job_ms: 3600091
## Slow Job Breakdown (>60s, top 10)
- 3600s  Tier3 Weekly End-to-End Messaging Tests
- 3600s  PM Review — BuildBid (Weekly Monday 10 AM)
- 435s  Lenny Fumemory Sync Run
- 430s  prompt-stacks:nightly-sync-review
- 420s  JiraFlow Hourly Synthetics (Lenny)
- 322s  Rosie Hourly Self-Improvement
- 306s  logging:daily-rotation
- 300s  meeting:poll-business-hours
- 299s  health:morning-pipeline
- 287s  Macklemore Hourly Self-Improvement
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 459
- gateway_embedded_api_rate_limit_unique_minutes(window): 47
- node_gateway_etimedout(window): 10
- llm_profile_failover(window): 15
- llm_failover_errors(window): 16
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 0
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 0
- gateway_telegram_chat_not_found(window): 0
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 2
- platform_signal_warnings: 2
## Issues
- ca106b60-5335-4116-b729-35ba1ff976e0 | Tier3 Weekly End-to-End Messaging Tests | status=error | consecutiveErrors=7 | stale=false | neverRan=false
- 9e1affda-5cb2-4b64-8c42-98b309b8a572 | health:morning-pipeline | status=error | consecutiveErrors=7 | stale=false | neverRan=false
- 0bd7e1e3-7259-4252-8640-4c8ce91d1451 | meeting:poll-business-hours | status=error | consecutiveErrors=3 | stale=false | neverRan=false
- fd863934-8d5d-4949-a824-635587d90d7b | PM Review — BuildBid (Weekly Monday 10 AM) | status=error | consecutiveErrors=9 | stale=false | neverRan=false
- 349915c2-9c10-4091-9cb3-cc2d98d3a48a | JiraFlow Hourly Synthetics (Lenny) | status=error | consecutiveErrors=2 | stale=false | neverRan=false
## Platform Signals Requiring Attention
- ⚠️ LLM profile failover 15x in window (Anthropic accounts timing out; check API status)
- ⚠️ FailoverError (LLM request timed out) 16x in window
## Platform Signals (Warnings)
- ⚠️ embedded API rate-limit sustained 47 unique minutes (warn >= 10); total lines=459
- ⚠️ node host gateway ETIMEDOUT events 10 (warn >= 10)

## Auto-Remediation
- ℹ️ Skipped gateway restart for embedded API rate-limit sustained (cooldown active, 3581s elapsed < 3600s, signal=47)

---
## memu_health_check

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=130ms)
- Latency samples(ms): 130 130 128 131 138
- p95 latency(ms): 138
✅ memU latency within target (<250ms median+p95): median=130ms, p95=138ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)

---
## memory_audit

## Summary
- files_scanned: 214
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

- ℹ️ Skipped non-network error for 'PM Review — BuildBid (Weekly Monday 10 AM)': 
- 🔄 Retrying job 'health:morning-pipeline' (9e1affda-5cb2-4b64-8c42-98b309b8a572) due to error: Error: cron: job execution timed out (timeout=600000ms)
  ✅ Triggered successfully
- ℹ️ Skipped non-network error for 'Tier3 Weekly End-to-End Messaging Tests': 
- 🔄 Retrying job 'meeting:poll-business-hours' (0bd7e1e3-7259-4252-8640-4c8ce91d1451) due to error: Error: cron: job execution timed out (timeout=600000ms)
  ✅ Triggered successfully
- 🔄 Retrying job 'JiraFlow Hourly Synthetics (Lenny)' (349915c2-9c10-4091-9cb3-cc2d98d3a48a) due to error: Error: cron: job execution timed out (timeout=600000ms)
  ✅ Triggered successfully
- 🔄 Retrying job 'Macklemore Edrive Sync' (ebdbfc4a-45a2-4871-b579-dd8f26495679) due to error: cron: job execution timed out (timeout=600000ms)
  ✅ Triggered successfully
- ℹ️ Skipped non-network error for 'Tier2 Weekly Live LLM Tests': 

📊 Retry summary: attempts=4, succeeded=4, failed=0, cooldown_skips_rate_limit=0, cooldown_skips_timeout=0, max_retries_per_run=4

---
## delivery_queue_cleanup


## Summary
- Purged: 0 | Kept: 0 | Archived to: /Users/mfethe/.openclaw/delivery-queue/archived

---
✅ Summary: all diagnostic scripts passed
_Generated by run_all.sh_
