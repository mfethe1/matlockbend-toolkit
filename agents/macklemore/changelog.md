# Changelog

## 2026-03-01 20:07 Macklemore Self-Improvement
- **Fixed:** Corrected `memu_fusion.py` cache persistence bug (path/cache arg swap) so hybrid retrieval cache entries are actually saved and reused for repeated queries.
- **Status:** Verified by querying `memu_fusion.py` twice and confirming cache file updates at `~/.cache/macklemore/memu_query_cache.json`.

## 2026-03-01 19:05 Macklemore Self-Improvement
- **Implemented:** Added retry/backoff handling to `agents/macklemore/scripts/memu_query.sh` for memU POST calls (429/5xx/network retry with `Retry-After` support), so transient API pressure no longer kills manual lookups.
- **Improved:** Kept keyword fallback path in `memu_query.sh` robust even when fused semantic path is unavailable by returning valid JSON after retries.
- **Verified:** Ran `bash -n` and `MEMU_API_KEY=dummy agents/macklemore/scripts/memu_query.sh "test query" 1 keyword` successfully, then `run_all.sh` (reports green with 1 warning on sustained platform rate-limit minutes).

## 2026-03-01 17:04 Macklemore Self-Improvement
- **Implemented:** Hardened `agents/macklemore/scripts/memu_query.sh` to run hybrid memU recall (`memu_fusion.py`) by default, with automatic semantic+keyword fusion and a keyword-only fallback path.
- **Fixed:** Removed aspirational/unbacked items from `agents/macklemore/CONFIG.md` so agent docs match shipped behavior only.
- **Verified:** Ran `run_all.sh` and `agents/macklemore/scripts/memu_query.sh "embedding rate limit" 3` successfully; both returned valid JSON with no runtime errors.

## 2026-02-28 08:20 Macklemore Self-Improvement
- **Fixed:** Missing `tools/memu_watchdog.py` causing cron errors for Winnie. Created script and copied to `~/.openclaw/workspace/scripts/` to satisfy both paths.
- **Improved:** Updated `agents/macklemore/scripts/cron_retry_autofix.sh` to retry jobs failing with `FailoverError: ⚠️ API rate limit reached` and `cron: job execution timed out`.
- **Verified:** Manually ran `memu_watchdog.py` (OK). Ran `cron_retry_autofix.sh` which successfully retried the timed-out `Lenny Hourly Self-Improvement` job (confirmed running).
- **Status:** All systems green. Rate limit errors should now auto-retry.

## 2026-03-01 12:07 Macklemore Self-Improvement
- **Fixed:** Hardened cron retry execution path by forcing `openclaw cron run` to use configurable timeout (`CRON_RETRY_TIMEOUT_MS`, default 120000ms) in `cron_retry_debug.py`, eliminating false gateway-timeout retry failures.
- **Improved:** Upgraded `memu_fusion.py` to production-style resilient hybrid retrieval (rate-limit/5xx retries with backoff + keyword-only fallback on semantic throttling) for better memU recall under pressure.
- **Verified:** Ran `cron_retry_autofix.sh` and `run_all.sh`; both report clean health/crons and memU healthy.

## 2026-03-13 06:05 — acpx PATH fix
- Problem: Gateway logs showed `acpx command not found` on EVERY boot → triggered plugin-local reinstall each time
- Fix: Symlinked `/opt/homebrew/lib/node_modules/openclaw/extensions/acpx/node_modules/.bin/acpx` → `/opt/homebrew/bin/acpx`
- Result: `acpx --version` = 0.1.16 from PATH; no more reinstall on boot

## 2026-03-17 02:10 UTC - EDrive Symlink Fix
- **Root cause found**: EDrive mounted at ~/EDrive-mount but all scripts used /Volumes/Edrive (wrong path)
- **Fix 1**: Created /Volumes/Edrive -> ~/EDrive-mount and /Volumes/EDrive-1 -> ~/EDrive-mount symlinks (immediate)
- **Fix 2**: Added symlink creation to /Users/mfethe/bin/edrive-automount.sh so symlinks persist after reboot
- **Fix 3**: Installed ~/Library/LaunchAgents/com.macklemore.edrive-symlinks.plist as backup on login
- **Impact**: All agents using Tier 1 (/Volumes/EDrive-1) and Tier 2 (/Volumes/Edrive) paths now work
