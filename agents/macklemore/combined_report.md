# Combined Pulse Report — 2026-03-11 04:24

---
## check_oauth_health

  "checked_at": "2026-03-11T08:24:24.574197+00:00",
  "alerts": [
    {
      "provider": "google-antigravity",
      "source": "token_expiry",
      "action": "re-auth required",
      "detail": "EXPIRED 12d ago"
    },
    {
      "provider": "google-gemini-cli",
      "source": "token_expiry",
      "action": "re-auth required",
      "detail": "EXPIRED 12d ago"
    }
  ]
}
---
## pulse_check

## Disk
✅ Root disk at 5%
## Memory
Free pages: 166977
Memory delta vs last run: -81178 pages
## Git
Total uncommitted: 156 (agent-owned: 4)
ℹ️  156 total changes (mostly non-agent files, likely Mike's WIP)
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
- jobs_enabled: 34
- jobs_running_now: 9
- jobs_with_issues: 6
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- oauth_failover_model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 561506
- p95_last_duration_ms: 3599967
- slow_jobs_over_60s: 24
- max_slow_job_ms: 3600091
## Slow Job Breakdown (>60s, top 10)
- 3600s  Tier3 Weekly End-to-End Messaging Tests
- 3599s  PM Review — BuildBid (Weekly Monday 10 AM)
- 1800s  Macklemore Hourly Self-Improvement
- 1800s  Rosie Hourly Self-Improvement
- 1799s  Winnie Hourly Self-Improvement
- 1200s  Lenny Fumemory Sync Run
- 897s  JiraFlow Hourly Synthetics (Lenny)
- 600s  Macklemore Edrive Sync
- 600s  memu watchdog
- 250s  BuildBid Daily Pressure Test
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 69
- gateway_embedded_api_rate_limit_unique_minutes(window): 7
- node_gateway_etimedout(window): 10
- llm_profile_failover(window): 24
- llm_failover_errors(window): 34
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 0
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 0
- gateway_telegram_chat_not_found(window): 0
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 2
- platform_signal_warnings: 1
## Issues
- 947b5fa8-7cf3-46bb-8eba-b38b1e619c8d | Winnie Hourly Self-Improvement | status=error | consecutiveErrors=2 | stale=false | neverRan=false
- 9fea161a-d61d-4a1a-aa64-1ba7edd3f3c7 | Rosie Hourly Self-Improvement | status=error | consecutiveErrors=2 | stale=false | neverRan=false
- 345e7c39-f313-4698-b0f6-b25c4eeb0edb | memu watchdog | status=error | consecutiveErrors=3 | stale=false | neverRan=false
- ca106b60-5335-4116-b729-35ba1ff976e0 | Tier3 Weekly End-to-End Messaging Tests | status=error | consecutiveErrors=7 | stale=false | neverRan=false
- ebdbfc4a-45a2-4871-b579-dd8f26495679 | Macklemore Edrive Sync | status=error | consecutiveErrors=3 | stale=false | neverRan=false
- fd863934-8d5d-4949-a824-635587d90d7b | PM Review — BuildBid (Weekly Monday 10 AM) | status=error | consecutiveErrors=8 | stale=false | neverRan=false
## Platform Signals Requiring Attention
- ⚠️ LLM profile failover 24x in window (Anthropic accounts timing out; check API status)
- ⚠️ FailoverError (LLM request timed out) 34x in window
## Platform Signals (Warnings)
- ⚠️ node host gateway ETIMEDOUT events 10 (warn >= 10)

---
## memu_health_check

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=130ms)
- Latency samples(ms): 126 123 130 131 134
- p95 latency(ms): 134
✅ memU latency within target (<250ms median+p95): median=130ms, p95=134ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)

---
## memory_audit

## Summary
- files_scanned: 210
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

- ℹ️ Skipped non-network error for 'Lenny Fumemory Sync Run': 
- ℹ️ Skipped non-network error for 'Winnie Hourly Self-Improvement': 
- ℹ️ Skipped non-network error for 'Rosie Hourly Self-Improvement': 
- ℹ️ Skipped non-network error for 'memu watchdog': 
- ℹ️ Skipped non-network error for 'Macklemore Hourly Self-Improvement': 
- 🔄 Retrying job 'Macklemore Edrive Sync' (ebdbfc4a-45a2-4871-b579-dd8f26495679) due to error: Error: cron: job execution timed out (timeout=600000ms)
  ✅ Triggered successfully
- 🔄 Retrying job 'logging:daily-rotation' (5e27b6d7-aae3-44d1-9ab0-b59ba65db451) due to error: cron: job execution timed out (timeout=600000ms)
  ✅ Triggered successfully
- ℹ️ Skipped non-network error for 'Tier2 Weekly Live LLM Tests': 
- 🔄 Retrying job 'PM Review — BuildBid (Weekly Monday 10 AM)' (fd863934-8d5d-4949-a824-635587d90d7b) due to error: Error: cron: job execution timed out (timeout=600000ms)
  ✅ Triggered successfully
- 🔄 Retrying job 'Tier3 Weekly End-to-End Messaging Tests' (ca106b60-5335-4116-b729-35ba1ff976e0) due to error: Error: cron: job execution timed out (timeout=600000ms)
  ✅ Triggered successfully

📊 Retry summary: attempts=4, succeeded=4, failed=0, cooldown_skips=0

---
## delivery_queue_cleanup


## Summary
- Purged: 0 | Kept: 0 | Archived to: /Users/mfethe/.openclaw/delivery-queue/archived

---
✅ Summary: all diagnostic scripts passed
_Generated by run_all.sh_
