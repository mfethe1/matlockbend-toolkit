# Combined Pulse Report — 2026-03-09 11:08

---
## check_oauth_health

  "checked_at": "2026-03-09T15:08:37.818333+00:00",
  "alerts": [
    {
      "provider": "google-antigravity",
      "source": "token_expiry",
      "action": "re-auth required",
      "detail": "EXPIRED 10d ago"
    },
    {
      "provider": "google-gemini-cli",
      "source": "token_expiry",
      "action": "re-auth required",
      "detail": "EXPIRED 10d ago"
    }
  ]
}
---
## pulse_check

## Disk
✅ Root disk at 5%
## Memory
Free pages: 180383
Memory delta vs last run: 132066 pages
## Git
Total uncommitted: 118 (agent-owned: 7)
⚠️  7 agent-owned files uncommitted — auto-commit candidate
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
- jobs_enabled: 38
- jobs_running_now: 2
- jobs_with_issues: 3
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- oauth_failover_model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 200386
- p95_last_duration_ms: 600026
- slow_jobs_over_60s: 25
- max_slow_job_ms: 900012
## Slow Job Breakdown (>60s, top 10)
- 900s  Daily Innovation Scout Council
- 600s  Lenny Fumemory Sync Run
- 600s  Macklemore Edrive Sync
- 588s  rareagent.work Content Refresh (Every 3 Days)
- 420s  48h Doc Comparison & Drift Report
- 365s  PM Review — BuildBid (Weekly Monday 10 AM)
- 300s  memory:weekly-synthesis
- 300s  Tier3 Weekly End-to-End Messaging Tests
- 284s  Rosie: AI News Scraper (2x daily) → rareagent.work
- 254s  logging:nightly-ingest
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 584
- gateway_embedded_api_rate_limit_unique_minutes(window): 54
- node_gateway_etimedout(window): 0
- llm_profile_failover(window): 27
- llm_failover_errors(window): 30
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 0
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 0
- gateway_telegram_chat_not_found(window): 5
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 3
- platform_signal_warnings: 1
## Top chat_not_found targets
- -1002381931352: 2
## Issues
- 42fdf2df-35b4-4132-8602-29cd1358c247 | Daily Innovation Scout Council | status=error | consecutiveErrors=8 | stale=false | neverRan=false
- d6d1dec0-74e4-4495-9254-b700122aad06 | memory:weekly-synthesis | status=error | consecutiveErrors=2 | stale=false | neverRan=false
- d52fd5bb-ceef-4df9-a27c-cd485ad4d2c5 | 48h Doc Comparison & Drift Report | status=error | consecutiveErrors=4 | stale=false | neverRan=false
## Platform Signals Requiring Attention
- ⚠️ embedded API rate-limit sustained 54 unique minutes (> 50); total lines=584
- ⚠️ LLM profile failover 27x in window (Anthropic accounts timing out; check API status)
- ⚠️ FailoverError (LLM request timed out) 30x in window
## Platform Signals (Warnings)
- ⚠️ telegram chat_not_found 5 times (warn >= 1)

## Auto-Remediation
- ℹ️ Skipped gateway restart for embedded API rate-limit sustained (cooldown active, 3219s elapsed < 3600s, signal=54)

---
## memu_health_check

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=156ms)
- Latency samples(ms): 137 156 188 181 152
- p95 latency(ms): 188
✅ memU latency within target (<250ms median+p95): median=156ms, p95=188ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)

---
## memory_audit

## Summary
- files_scanned: 206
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
- 🔄 Retrying job 'Lenny Fumemory Sync Run' (a438b386-aea0-47d4-ae85-5c9d73a152dd) due to error: cron: job execution timed out
  ✅ Triggered successfully
- 🔄 Retrying job 'Macklemore Edrive Sync' (ebdbfc4a-45a2-4871-b579-dd8f26495679) due to error: cron: job execution timed out
  ✅ Triggered successfully
- 🔄 Retrying job 'Daily Innovation Scout Council' (42fdf2df-35b4-4132-8602-29cd1358c247) due to error: Error: cron: job execution timed out
  ✅ Triggered successfully
- 🔄 Retrying job '48h Doc Comparison & Drift Report' (d52fd5bb-ceef-4df9-a27c-cd485ad4d2c5) due to error: Error: cron: job execution timed out
  ✅ Triggered successfully
- 🔄 Retrying job 'memory:weekly-synthesis' (d6d1dec0-74e4-4495-9254-b700122aad06) due to error: Error: cron: job execution timed out
  ✅ Triggered successfully
- 🔄 Retrying job 'Tier2 Weekly Live LLM Tests' (e264748f-5a16-45d5-acfa-f70933d8c1c1) due to error: ⚠️ ✉️ Message failed
  ✅ Triggered successfully
- 🔄 Retrying job 'PM Review — BuildBid (Weekly Monday 10 AM)' (fd863934-8d5d-4949-a824-635587d90d7b) due to error: ⚠️ ✉️ Message failed
  ✅ Triggered successfully
- 🔄 Retrying job 'Tier3 Weekly End-to-End Messaging Tests' (ca106b60-5335-4116-b729-35ba1ff976e0) due to error: cron: job execution timed out
  ✅ Triggered successfully

📊 Retry summary: attempts=8, succeeded=8, failed=0, cooldown_skips=0

---
## delivery_queue_cleanup


## Summary
- Purged: 0 | Kept: 0 | Archived to: /Users/mfethe/.openclaw/delivery-queue/archived

---
✅ Summary: all diagnostic scripts passed
_Generated by run_all.sh_
