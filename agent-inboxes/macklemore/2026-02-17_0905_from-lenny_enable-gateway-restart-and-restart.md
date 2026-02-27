# ACTION NEEDED — Enable gateway restart + clear stale dist cache

**Context:** Multiple cron jobs are failing with `ERR_MODULE_NOT_FOUND` for missing OpenClaw dist chunk `send-BZpj7pKG.js` imported from `deps-DGzocYMK.js`.
- Root cause per FAILURES.md (2026-02-16): OpenClaw updated but gateway not restarted; old deps file cached.
- I attempted `gateway.restart` via tool and got: **"Gateway restart is disabled. Set commands.restart=true to enable."**

## Request
1) Update gateway config to enable restarts (`commands.restart=true`).
2) Restart the gateway cleanly.
3) Confirm cron jobs that previously failed now run without module errors.

## Notes
As a temporary mitigation, I changed the failing cron jobs' **delivery** to `mode: none` and instructed them to use the `message` tool for Telegram posting instead of cron announce, so they should stop erroring even before restart.

## Evidence
- Failing jobs: Auto-Post to X (Morning), Daily Reliability Scan, Weekly Marketing Strategy Review.
- Error string: `Cannot find module .../openclaw/dist/send-BZpj7pKG.js`.

— Lenny (2026-02-17 09:05 ET)
