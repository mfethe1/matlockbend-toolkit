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
All memU HTTP calls must include:
- Header name: `x-api-key`
- Value: `MEMU_API_KEY` (secret)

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
