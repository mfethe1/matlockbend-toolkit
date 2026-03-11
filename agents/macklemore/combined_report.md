# Combined Pulse Report — 2026-03-11 15:06

---
## check_oauth_health

  "checked_at": "2026-03-11T19:06:49.710075+00:00",
  "alerts": [
    {
      "provider": "google-antigravity",
      "source": "token_expiry",
      "action": "re-auth required",
      "detail": "EXPIRED 18d ago"
    },
    {
      "provider": "google-gemini-cli",
      "source": "token_expiry",
      "action": "re-auth required",
      "detail": "EXPIRED 18d ago"
    }
  ]
}
---
## pulse_check

## Disk
✅ Root disk at 6%
## Memory
Free pages: 207433
Memory delta vs last run: -99662 pages
## Git
Total uncommitted: 187 (agent-owned: 6)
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
- jobs_with_issues: 10
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- oauth_failover_model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 459831
- p95_last_duration_ms: 3600042
- slow_jobs_over_60s: 24
- max_slow_job_ms: 3600091
## Slow Job Breakdown (>60s, top 10)
- 3600s  Tier3 Weekly End-to-End Messaging Tests
- 3600s  PM Review — BuildBid (Weekly Monday 10 AM)
- 1800s  Winnie Hourly Self-Improvement
- 900s  Rosie: AI News Scraper (2x daily) → rareagent.work
- 900s  JiraFlow Hourly Synthetics (Lenny)
- 600s  logging:nightly-ingest
- 420s  logging:daily-rotation
- 300s  fumemory log ingest (nightly)
- 300s  health:morning-pipeline
- 300s  prompt-stacks:nightly-sync-review
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 276
- gateway_embedded_api_rate_limit_unique_minutes(window): 27
- node_gateway_etimedout(window): 10
- llm_profile_failover(window): 33
- llm_failover_errors(window): 40
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 0
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 0
- gateway_telegram_chat_not_found(window): 0
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 2
- platform_signal_warnings: 2
## Issues
- 947b5fa8-7cf3-46bb-8eba-b38b1e619c8d | Winnie Hourly Self-Improvement | status=error | consecutiveErrors=3 | stale=false | neverRan=false
- ca106b60-5335-4116-b729-35ba1ff976e0 | Tier3 Weekly End-to-End Messaging Tests | status=error | consecutiveErrors=7 | stale=false | neverRan=false
- 8cf5a895-e5be-45bc-a7f1-e42e00cd8625 | prompt-stacks:nightly-sync-review | status=error | consecutiveErrors=7 | stale=false | neverRan=false
- 9e1affda-5cb2-4b64-8c42-98b309b8a572 | health:morning-pipeline | status=error | consecutiveErrors=4 | stale=false | neverRan=false
- 0cd9558b-45a7-4ae3-81df-e06cffac3d46 | logging:nightly-ingest | status=error | consecutiveErrors=4 | stale=false | neverRan=false
- 5e27b6d7-aae3-44d1-9ab0-b59ba65db451 | logging:daily-rotation | status=error | consecutiveErrors=7 | stale=false | neverRan=false
- 74c717d7-056c-450c-b577-6fe3d60f0ae6 | fumemory log ingest (nightly) | status=error | consecutiveErrors=6 | stale=false | neverRan=false
- fd863934-8d5d-4949-a824-635587d90d7b | PM Review — BuildBid (Weekly Monday 10 AM) | status=error | consecutiveErrors=9 | stale=false | neverRan=false
- a4c2eb9d-68fc-4f6d-9454-8c91a1a0183a | Rosie: AI News Scraper (2x daily) → rareagent.work | status=error | consecutiveErrors=5 | stale=false | neverRan=false
- 349915c2-9c10-4091-9cb3-cc2d98d3a48a | JiraFlow Hourly Synthetics (Lenny) | status=error | consecutiveErrors=2 | stale=false | neverRan=false
## Platform Signals Requiring Attention
- ⚠️ LLM profile failover 33x in window (Anthropic accounts timing out; check API status)
- ⚠️ FailoverError (LLM request timed out) 40x in window
## Platform Signals (Warnings)
- ⚠️ embedded API rate-limit sustained 27 unique minutes (warn >= 10); total lines=276
- ⚠️ node host gateway ETIMEDOUT events 10 (warn >= 10)

## Auto-Remediation
- ℹ️ Skipped gateway restart for embedded API rate-limit sustained (cooldown active, 2291s elapsed < 3600s, signal=27)

---
## memu_health_check

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=136ms)
- Latency samples(ms): 271 342 132 128 136
- p95 latency(ms): 342
ℹ️  Isolated tail-latency spike (median=136ms, p95=342ms, samples>=250ms=2/5); not paging
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)

---
## memory_audit

## Summary
- files_scanned: 212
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

- ℹ️ Skipped non-network error for 'JiraFlow Hourly Synthetics (Lenny)': 
- 🔄 Retrying job 'Rosie: AI News Scraper (2x daily) → rareagent.work' (a4c2eb9d-68fc-4f6d-9454-8c91a1a0183a) due to error: Error: cron: job execution timed out (timeout=600000ms)
  ✅ Triggered successfully
- ℹ️ Skipped non-network error for 'Winnie Hourly Self-Improvement': 
- 🔄 Retrying job 'logging:daily-rotation' (5e27b6d7-aae3-44d1-9ab0-b59ba65db451) due to error: Error: cron: job execution timed out (timeout=600000ms)
  ✅ Triggered successfully
- ℹ️ Skipped non-network error for 'logging:nightly-ingest': 
- 🔄 Retrying job 'prompt-stacks:nightly-sync-review' (8cf5a895-e5be-45bc-a7f1-e42e00cd8625) due to error: Error: cron: job execution timed out (timeout=600000ms)
  ✅ Triggered successfully
- 🔄 Retrying job 'fumemory log ingest (nightly)' (74c717d7-056c-450c-b577-6fe3d60f0ae6) due to error: Error: cron: job execution timed out (timeout=600000ms)
  ✅ Triggered successfully
- 🔄 Retrying job 'health:morning-pipeline' (9e1affda-5cb2-4b64-8c42-98b309b8a572) due to error: Error: cron: job execution timed out (timeout=600000ms)
  ✅ Triggered successfully
- ℹ️ Skipped non-network error for 'Tier2 Weekly Live LLM Tests': 
- ℹ️ Skipped non-network error for 'PM Review — BuildBid (Weekly Monday 10 AM)': 
- ℹ️ Skipped non-network error for 'Tier3 Weekly End-to-End Messaging Tests': 

📊 Retry summary: attempts=5, succeeded=5, failed=0, cooldown_skips_rate_limit=0, cooldown_skips_timeout=0

---
## delivery_queue_cleanup


## Summary
- Purged: 0 | Kept: 0 | Archived to: /Users/mfethe/.openclaw/delivery-queue/archived

---
✅ Summary: all diagnostic scripts passed
_Generated by run_all.sh_
