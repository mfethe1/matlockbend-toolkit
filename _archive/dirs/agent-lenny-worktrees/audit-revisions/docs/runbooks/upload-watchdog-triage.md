# Upload Regression Watchdog Triage Runbook

## Purpose
The upload watchdog validates the upload critical path on a rolling hourly cadence and raises an alert when authenticated **small-file upload success rate drops below 100%**.

- Script: `scripts/upload_regression_watchdog.ts`
- Command: `npm run watchdog:upload`
- Reports:
  - `reports/upload-watchdog/latest.md`
  - `reports/upload-watchdog/latest.json`
  - `reports/upload-watchdog/history.jsonl`

## Modes
### Passive mode (default, safe)
No live network dependency. This records a heartbeat and keeps backlog/report wiring active.

```bash
npm run watchdog:upload
```

### Live mode (opt-in)
Runs real upload checks against the configured environment.

```bash
UPLOAD_WATCHDOG_LIVE=1 \
UPLOAD_WATCHDOG_BASE_URL=https://buildbid.app \
UPLOAD_WATCHDOG_TOKEN=<valid_bearer_token> \
npm run watchdog:upload
```

## Hourly scheduling
Use your scheduler (cron/GitHub Actions/etc.) to run hourly.

Example cron:

```cron
0 * * * * cd /path/to/construction-bid-app && UPLOAD_WATCHDOG_LIVE=1 UPLOAD_WATCHDOG_BASE_URL=https://buildbid.app UPLOAD_WATCHDOG_TOKEN=$UPLOAD_WATCHDOG_TOKEN npm run watchdog:upload >> reports/upload-watchdog/cron.log 2>&1
```

## Checks executed
1. `POST /api/upload` without token must return `401`.
2. `POST /api/upload` with malformed token must return `401`.
3. `POST /api/upload` with valid token + tiny PDF must return `200` (small-file critical path).

## Alert rule
Alert if rolling success rate over the configured window (default 24h) is below 100% for check #3.

- Config: `UPLOAD_WATCHDOG_WINDOW_HOURS` (default `24`)
- Gate integration: `scripts/launch_readiness_gate.ts` fails when rolling rate < 100%

## Triage steps when alert fires
1. **Confirm blast radius**
   - Open `reports/upload-watchdog/latest.md` and `latest.json`.
   - Verify which check failed and whether it is auth guard vs authenticated upload path.
2. **Reproduce manually**
   - Re-run live watchdog with same env to rule out transient network issues.
3. **Inspect upload API health**
   - Check `/api/upload` route deploy status and recent logs.
   - Review auth provider status (Supabase/JWT verification).
4. **Inspect storage + downstream dependencies**
   - Validate R2/S3 credentials and bucket reachability.
   - Check parsing/model provider dependency for small-file path.
5. **Classify incident**
   - Auth regression (`401`/`403` unexpected)
   - Upload infra/storage regression
   - Parser/model downstream regression
6. **Mitigate**
   - Roll back suspect deploy or feature flag affecting upload pipeline.
   - Add temporary circuit breaker if downstream dependency is degraded.
7. **Close loop**
   - Re-run watchdog until rolling success returns to 100%.
   - Update `REVIEW-BACKLOG.md` with root cause and fix commit SHA.

## Exit criteria
- Last run is PASS.
- Rolling small-file success rate in window is 100%.
- Backlog entry updated with owner + timestamp.
