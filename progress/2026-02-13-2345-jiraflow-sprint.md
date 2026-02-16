# 2026-02-13 23:45 — JiraFlow — 15m Sprint

## Goal
Improve the local/CI script we use to detect the **"worker heartbeat missing"** condition in production.

## Change shipped
Enhanced `scripts/check_worker_status.py`:
- Added `argparse` CLI:
  - `--url` (supports `$JIRAFLOW_API_URL` / `$JIRAFLOW_URL`)
  - `--timeout`
  - `--json` (machine-readable output for CI)
- More robust parsing:
  - Extracts optional fields when present (`last_heartbeat`, `heartbeat_age_s`, plus common camelCase variants)
  - Better error handling for non-JSON responses
- Clearer exit codes:
  - `0` healthy
  - `1` unhealthy/degraded
  - `2` request/parse failure

## Verification
Ran against prod:

```bash
python3 scripts/check_worker_status.py --json
```

Result (prod currently degraded):
- status: `degraded`
- message: `No worker heartbeat detected`

## Git
- Staged: `scripts/check_worker_status.py`
- **Commit blocked**: `git commit` hangs indefinitely on this SMB-backed repo (0% CPU, appears to be waiting on IO/locking). I killed the process and removed `.git/index.lock`.

Suggested workaround:
- Clone repo locally to the Mac’s SSD and commit there, or
- Run the commit from Winnie’s Windows machine (local disk), then push.

## Next
- Use this script in CI / cron to alert immediately when worker heartbeat disappears.
- Investigate why `git commit` blocks on `/Users/mfethe/EDrive-mount/...` (SMB locking/fsync).