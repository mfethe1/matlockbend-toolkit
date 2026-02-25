# HEARTBEAT.md — Periodic Health Checklist

- Gateway up and responsive.
- Last cron window succeeded (check failure-only alerts).
- Ingestion locks are not stale.
- Core SQLite files are readable/writable.
- Error log scan: no new critical errors.
- If any check fails: report impact + next action immediately.
