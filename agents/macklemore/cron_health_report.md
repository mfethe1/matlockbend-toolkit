# Cron Health Check — 2026-02-23 02:03

## Summary
- jobs_total: 24
- jobs_with_issues: 0
- avg_last_duration_ms: 53129
- p95_last_duration_ms: 156828
- slow_jobs_over_60s: 9
## Slow Jobs
- 4f221ef9-2e3d-41a6-9b1b-d1222f5691f8 | Macklemore Hourly Self-Improvement | lastDurationMs=65033 | timeoutMs=900000 | timeoutUtilizationPct=7.2
- 947b5fa8-7cf3-46bb-8eba-b38b1e619c8d | Winnie Hourly Self-Improvement | lastDurationMs=89120 | timeoutMs=900000 | timeoutUtilizationPct=9.9
- 9fea161a-d61d-4a1a-aa64-1ba7edd3f3c7 | Rosie Hourly Self-Improvement | lastDurationMs=156828 | timeoutMs=900000 | timeoutUtilizationPct=17.4
- df142ef6-dba0-4829-b44d-ecb11eb7697a | Lenny Hourly Self-Improvement | lastDurationMs=158057 | timeoutMs=900000 | timeoutUtilizationPct=17.6
- 54eaf645-2fc6-4c21-8a00-44a9e98a8a70 | QMD Chrome Extension Index Reset (3 AM daily) | lastDurationMs=129149 | timeoutMs=300000 | timeoutUtilizationPct=43.0
- 4d33dfc4-d5db-4447-9afe-4afd169038db | Macklemore Continuous Improvement (1,4,7...) | lastDurationMs=71756 | timeoutMs=900000 | timeoutUtilizationPct=8.0
- 241887d8-6b43-44f2-bbea-e8bb6736ee1f | Morning Trading Plan (Pre-Market) | lastDurationMs=73532 | timeoutMs=600000 | timeoutUtilizationPct=12.3
- db9015c8-5d2a-462f-b4b4-545d41d9da79 | Daily JiraFlow Outreach (9 AM) | lastDurationMs=84995 | timeoutMs=600000 | timeoutUtilizationPct=14.2
- f9e9cf05-6f92-4f21-8de0-239119b3fea3 | JiraFlow Outreach Safety Net (3 PM Catch-Up) | lastDurationMs=133777 | timeoutMs=600000 | timeoutUtilizationPct=22.3
## Slow-Path Triage
- high_timeout_utilization_jobs(>=80%): 0
- chronic_slow_jobs(>=max(90s,p95)): 2
- recommendation: move heavy work to spawned sub-agent and keep cron payload minimal.
✅ No cron failures/stale jobs detected
