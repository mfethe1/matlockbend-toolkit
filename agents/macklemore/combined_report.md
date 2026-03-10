# Combined Pulse Report — 2026-03-10 13:20

---
## check_oauth_health

  "checked_at": "2026-03-10T17:20:42.659202+00:00",
  "alerts": [
    {
      "provider": "google-antigravity",
      "source": "token_expiry",
      "action": "re-auth required",
      "detail": "EXPIRED 16d ago"
    },
    {
      "provider": "google-gemini-cli",
      "source": "token_expiry",
      "action": "re-auth required",
      "detail": "EXPIRED 16d ago"
    }
  ]
}
---
## pulse_check

## Disk
✅ Root disk at 5%
## Memory
Free pages: 4229
Memory delta vs last run: -123090 pages
⚠️  Severe memory drop (>100000 pages since last run, <328MB free)
### Top Memory Processes
- 40366 openclaw-gateway 14.0 3516176
- 39031 openclaw-gateway  6.4 1620528
- 30268 /System/Library/  2.8 695344
-   657 /System/Library/  1.5 371456
-  9946 /Applications/Go  1.2 305728
- 40507 openclaw-node     1.0 243728
⚠️  Low free pages (<10000) — memory pressure risk
## Git
Total uncommitted: 139 (agent-owned: 6)
⚠️  6 agent-owned files uncommitted — auto-commit candidate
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
- jobs_running_now: 3
- jobs_with_issues: 5
- jobs_with_invalid_model_refs: 0
- model_autofixes_applied: 0
- oauth_failover_model_autofixes_applied: 0
- delivery_target_autofixes_applied: 0
- avg_last_duration_ms: 192722
- p95_last_duration_ms: 600012
- slow_jobs_over_60s: 27
- max_slow_job_ms: 680304
## Slow Job Breakdown (>60s, top 10)
- 680s  Rosie: AI News Scraper (2x daily) → rareagent.work
- 600s  48h Doc Comparison & Drift Report
- 600s  PM Review — BuildBid (Weekly Monday 10 AM)
- 600s  Macklemore Pulse (:00)
- 376s  Macklemore Hourly Self-Improvement
- 302s  Lenny Fumemory Sync Run
- 300s  Daily Innovation Scout Council
- 300s  memory:weekly-synthesis
- 300s  Tier3 Weekly End-to-End Messaging Tests
- 287s  Macklemore Edrive Sync
- log_window_minutes: 180
- gateway_embeddings_quota_errors(window): 0
- gateway_embedded_api_rate_limit(window): 585
- gateway_embedded_api_rate_limit_unique_minutes(window): 46
- node_gateway_etimedout(window): 10
- llm_profile_failover(window): 3
- llm_failover_errors(window): 6
- node_module_missing_ignore(window): 0
- node_module_missing_ignore_recovered_now: false
- gateway_delivery_recovery_budget_exceeded(window_lines): 0
- gateway_delivery_recovery_budget_exceeded(window_unique_runs): 0
- gateway_telegram_chat_not_found(window): 0
- gateway_telegram_chat_not_found_legacy_alias(window): 0
- platform_signal_issues: 2
- platform_signal_warnings: 2
## Issues
- 42fdf2df-35b4-4132-8602-29cd1358c247 | Daily Innovation Scout Council | status=error | consecutiveErrors=10 | stale=false | neverRan=false
- ca106b60-5335-4116-b729-35ba1ff976e0 | Tier3 Weekly End-to-End Messaging Tests | status=error | consecutiveErrors=2 | stale=false | neverRan=false
- d6d1dec0-74e4-4495-9254-b700122aad06 | memory:weekly-synthesis | status=error | consecutiveErrors=4 | stale=false | neverRan=false
- fd863934-8d5d-4949-a824-635587d90d7b | PM Review — BuildBid (Weekly Monday 10 AM) | status=error | consecutiveErrors=2 | stale=false | neverRan=false
- d52fd5bb-ceef-4df9-a27c-cd485ad4d2c5 | 48h Doc Comparison & Drift Report | status=error | consecutiveErrors=7 | stale=false | neverRan=false
## Platform Signals Requiring Attention
- ⚠️ LLM profile failover 3x in window (Anthropic accounts timing out; check API status)
- ⚠️ FailoverError (LLM request timed out) 6x in window
## Platform Signals (Warnings)
- ⚠️ embedded API rate-limit sustained 46 unique minutes (warn >= 10); total lines=585
- ⚠️ node host gateway ETIMEDOUT events 10 (warn >= 10)

## Auto-Remediation
- ℹ️ Skipped gateway restart for embedded API rate-limit sustained (cooldown active, 3439s elapsed < 3600s, signal=46)

---
## memu_health_check

## Endpoint
- Base: https://api-production-86f5.up.railway.app/api/v1/memu
✅ Health endpoint OK (http=200, latency=159ms)
- Latency samples(ms): 183 172 159 137 144
- p95 latency(ms): 183
✅ memU latency within target (<250ms median+p95): median=159ms, p95=183ms
## Auth Contract
✅ Search endpoint enforces auth (http=401)
✅ Search-text endpoint enforces auth (http=401)
✅ Add endpoint enforces auth (http=401)
## Authenticated Roundtrip
✅ Authenticated add+search roundtrip OK (auth_mode=x-memu-key)

---
## memory_audit

## Summary
- files_scanned: 209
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

- ℹ️ Skipped non-network error for 'Macklemore Pulse (:00)': 
- 🔄 Retrying job 'Macklemore Daily Config & Memory Backup' (0159b5d7-5149-45f7-87f6-e906db57e5b6) due to error: Error: cron: job execution timed out
  ✅ Triggered successfully
- 🔄 Retrying job '48h Doc Comparison & Drift Report' (d52fd5bb-ceef-4df9-a27c-cd485ad4d2c5) due to error: Error: cron: job execution timed out
  ✅ Triggered successfully
- ℹ️ Skipped non-network error for 'Daily Innovation Scout Council': 
- 🔄 Retrying job 'memory:weekly-synthesis' (d6d1dec0-74e4-4495-9254-b700122aad06) due to error: Error: cron: job execution timed out
  ✅ Triggered successfully
- ℹ️ Skipped non-network error for 'Tier2 Weekly Live LLM Tests': 
- 🔄 Retrying job 'PM Review — BuildBid (Weekly Monday 10 AM)' (fd863934-8d5d-4949-a824-635587d90d7b) due to error: Error: cron: job execution timed out
  ✅ Triggered successfully
- 🔄 Retrying job 'Tier3 Weekly End-to-End Messaging Tests' (ca106b60-5335-4116-b729-35ba1ff976e0) due to error: Error: cron: job execution timed out
  ✅ Triggered successfully

📊 Retry summary: attempts=5, succeeded=5, failed=0, cooldown_skips=0

---
## delivery_queue_cleanup


## Summary
- Purged: 0 | Kept: 0 | Archived to: /Users/mfethe/.openclaw/delivery-queue/archived

---
✅ Summary: all diagnostic scripts passed
_Generated by run_all.sh_
