# memU (Multi-agent memory) — Contract (Unbreakable)

## TL;DR
- **Local agents never touch Postgres directly.**
- Local agents talk to **JiraFlow API HTTPS endpoints** only.
- Postgres stays private inside Railway.

---

## Base URLs
- **PROD:** `https://api-production-86f5.up.railway.app`
- **STAGING:** `https://api-staging-5871.up.railway.app` (optional)

## Auth
Canonical contract (effective now):
- **Primary header:** `X-MemU-Key: <MEMU_API_KEY>`
- **Compatibility header:** `X-API-Key: <MEMU_API_KEY>` (legacy support; monitored for drift)

### Auth contract matrix (live-probed)
| Endpoint | X-MemU-Key | X-API-Key | Notes |
|---|---:|---:|---|
| `/api/v1/memu/health` | required for authenticated probe | accepted for compatibility probe | public probe may still return service health |
| `/api/v1/memu/search` | ✅ primary | ⚠️ compatibility-only (do not rely long-term) | clients should send `X-MemU-Key` |
| `/api/v1/memu/search-text` | ✅ primary | ⚠️ compatibility-only (do not rely long-term) | diagnostics include fallback mode check |
| `/api/v1/memu/add` | ✅ primary | ⚠️ compatibility-only (do not rely long-term) | hourly checks can verify write→read visibility |

Evidence artifacts are written to `memu-dashboard/reports/auth-contract-check-*.json` by hourly guards.

---

## Endpoints

### Health
`GET /api/v1/memu/health`

Response (example):
```json
{"ok":true,"db":"ok","schema":"ok","vector":"ok"}
```

### Upsert
`POST /api/v1/memu/upsert`

Request:
```json
{
  "content": "text to remember",
  "metadata": {
    "source": "telegram|whatsapp|file",
    "agent": "mack|rosie|winnie|lenny",
    "tags": ["decision","bug","process"],
    "ts": "2026-02-14T00:00:00Z"
  }
}
```

Response (example):
```json
{"ok":true,"id":123}
```

### Search
`POST /api/v1/memu/search`

Request:
```json
{"query":"what did we decide about memu?","k":5}
```

Response (example):
```json
{
  "ok": true,
  "results": [
    {"id": 123, "content": "…", "metadata": {"agent":"mack"}, "score": 0.82}
  ]
}
```

---

## Durable workflow: memu_health_and_repair

### Overview

`memu_health_and_repair` is a crash-resilient maintenance workflow that:
- performs `memU` health checks
- triggers repair actions when unhealthy
- re-verifies health after repair
- retries failures with configurable backoff
- escalates and emits events when max retries are exceeded
- resumes automatically from persisted state after process restarts

State is stored on disk at the configured workflow state directory as JSON so that the
workflow can continue after a crash.

### API for workflow runner

The workflow class is `MemUHealthAndRepairWorkflow` in:

- `fumemory/memu/temporal_workflow.py`

Constructor inputs:

- `run_id`: stable run identifier
- `health_check`: async callable `({attempt, state}) -> bool | dict`
- `repair`: async callable `({attempt, state}) -> bool | dict`
- `state_dir`: path where run state JSON files are stored
- `max_attempts`: number of repair/verify cycles before escalation
- `retry_delays_seconds`: backoff schedule (e.g., `[5, 30, 120]`)
- `on_event`: optional callback for each workflow event
- `publish_to_jetstream`: set True to attempt JetStream emit on each event

### Event schema

Each event includes:

- `workflow`: always `memu_health_and_repair`
- `run_id`
- `event` (`workflow_started`, `health_check_started`, `repair_started`, ...)
- `status`, `step`, `attempt`, `timestamp`
- optional payload like `ok`, `message`, `reason`, `repaired`

### Smoke/integration path

Run workflow with your own health + repair callables and a short state directory:

```python
workflow = MemUHealthAndRepairWorkflow(
    run_id="manual-check-1",
    health_check=my_memu_health_check,
    repair=my_memu_repair,
    state_dir="/tmp/memu-workflow",
    max_attempts=3,
    retry_delays_seconds=[5, 30, 120],
)
state = await workflow.run()
print(state.status, state.attempt, state.repaired)
```

If `JETSTREAM_URL` is set, events are also published to
`JETSTREAM_SUBJECT` (default `memu.workflow.events`) using best-effort emit.

### Session hook integration

Use `fumemory/memu/session_hook.py` to write/read session memory through integrated API routes.

- `SessionMemUHook.write_decision(...)` writes decision records with quality metadata.
- `SessionMemUHook.write_memory(...)` writes memory events with idempotency keys.
- `SessionMemUHook.search_text(...)` performs non-embedding retrieval for quick recall.

The hook sends both `X-MemU-Key` and compatibility `X-API-Key`, and uses bounded retry/backoff for transient failures.

## Smoke tests

### Local HTTP smoke test
```bash
export MEMU_BASE_URL="https://api-production-86f5.up.railway.app"
export MEMU_API_KEY="(private value)"
python3 tools/memu_smoke_test_http.py
```

### Railway DB smoke test (runs in Railway runtime only)
- Use `railway ssh -s memu-pgvector16` and run `psql` checks.

---

## Rules (non-negotiable)
1. **Local tools must not use `MEMU_DATABASE_URL`.**
2. **No `*.railway.internal` hostnames in local tools.**
3. Backward compatibility: change response shapes only by:
   - adding optional fields, or
   - bumping version (`/api/v2/...`).

---

## Schema change protocol
We will implement:
- `schema_version` table in Postgres
- Versioned migrations (Alembic or `migrations/*.sql`)

No ad-hoc manual schema changes.
