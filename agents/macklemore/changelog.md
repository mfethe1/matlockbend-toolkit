# Changelog

## 2026-02-28 08:20 Macklemore Self-Improvement
- **Fixed:** Missing `tools/memu_watchdog.py` causing cron errors for Winnie. Created script and copied to `~/.openclaw/workspace/scripts/` to satisfy both paths.
- **Improved:** Updated `agents/macklemore/scripts/cron_retry_autofix.sh` to retry jobs failing with `FailoverError: ⚠️ API rate limit reached` and `cron: job execution timed out`.
- **Verified:** Manually ran `memu_watchdog.py` (OK). Ran `cron_retry_autofix.sh` which successfully retried the timed-out `Lenny Hourly Self-Improvement` job (confirmed running).
- **Status:** All systems green. Rate limit errors should now auto-retry.
