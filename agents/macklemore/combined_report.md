# Combined Pulse Report — 2026-03-17 22:05

- run_mode: hourly

---
## check_oauth_health

  "checked_at": "2026-03-18T02:05:30.975271+00:00",
  "alerts": [
    {
      "provider": "openai-codex",
      "source": "token_expiry",
      "action": "refresh soon",
      "detail": "expires in 5d"
    },
    {
      "provider": "google-antigravity",
      "source": "token_expiry",
      "action": "re-auth required",
      "detail": "EXPIRED 24d ago"
    },
    {
      "provider": "google-gemini-cli",
      "source": "token_expiry",
      "action": "re-auth required",
      "detail": "EXPIRED 24d ago"
    }
  ]
}
---
## pulse_check

## Disk
✅ Root disk at 7%
## Memory
Free pages: 66562
Memory delta vs last run: -17708 pages
## Git
Total uncommitted: 268 (agent-owned: 6)
⚠️  6 agent-owned files uncommitted — auto-commit candidate
## EDrive
✅ EDrive mounted
## Railway
✅ JiraFlow API reachable (HTTP 200)
## Gateway
✅ OpenClaw process running

---
## cron_health_check

