# Decision Log

## 2026-03-09T14:16:55Z
- ALERT: memU health check failed at http://localhost:8711/api/v1/memu/health (connection refused).
- ACTION: Logged failure during heartbeat per HEARTBEAT.md; retry next cycle or restore local memU service.
2026-03-10 13:05 UTC: memU health check at localhost:8711 failed (Connection Refused). Will retry next cycle.
- 2026-03-10T19:15:48Z memU localhost health probe failed on heartbeat (`curl http://localhost:8711/api/v1/memu/health` connection refused); production memU was healthy earlier this hour, retry next cycle.
- 2026-03-11T14:06:00Z memU localhost health probe failed again during heartbeat (`curl http://localhost:8711/api/v1/memu/health` connection refused). Shared state synced successfully; local memU remains down or unreachable on port 8711. Retry next cycle and restore local memU service if this host is supposed to serve it.
2026-03-11T14:08:41Z | memU localhost:8711 unreachable during heartbeat; fallback API health is green at Railway.
2026-03-11T17:01:29Z | HEARTBEAT | memU localhost:8711 unreachable during heartbeat; fallback checks show gateway healthy; retry next cycle.
2026-03-11T18:22:00Z | HEARTBEAT | memU localhost:8711 still unreachable (curl exit 7); gateway healthy; shared_state synced; Lenny Fumemory Sync Run cron currently erroring and /tmp/fumemory is missing on host.
- 2026-03-11T19:41:09Z memU localhost health check failed (port 8711 unreachable); remote memU health is OK at api-production-86f5.up.railway.app. Retry local endpoint next cycle.
- 2026-03-11T20:32:40Z memU localhost:8711 unreachable; remote memU API healthy via self_improvement/memu_healthcheck.py (search/search-text/add all 200).
[Wed Mar 11 21:15:27 UTC 2026] memU health check failed (HTTP 000). Retrying next cycle.
2026-03-12T02:52:00Z | HEARTBEAT | memU localhost:8711 unreachable (curl exit 7) during heartbeat; Railway fallback health is OK. Gateway is healthy, but multiple cron jobs remain in error state including JiraFlow Hourly Synth, Macklemore Edrive Sync, logging rotation/ingest, prompt-stacks nightly, fumemory log ingest, and health morning pipeline. Lenny Fumemory Sync Run is currently running.
