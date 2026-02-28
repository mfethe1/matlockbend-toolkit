# memU Contract — MANDATORY for All Agents

**Effective: 2026-02-23 (supersedes /memories contract).**

## Verified Production Contract
Base: `https://api-production-86f5.up.railway.app/api/v1/memu`

| Action | Method | Path | Auth | Status |
|---|---|---|---|---|
| Health | GET | `/health` | none | ✅ 200 |
| Write | POST | `/upsert` | `X-MemU-Key` | ✅ 200 |
| Write alias | POST | `/add` | `X-MemU-Key` | ✅ 200 |
| Search | POST | `/search` | `X-MemU-Key` | ✅ 200 |
| Search alias | POST | `/search-text` | `X-MemU-Key` | ✅ 200 |
| Recent list | GET | `/recent?limit=N&agent=<id>` | `X-MemU-Key` | ✅ 200 |

**Deprecated / invalid for current backend:**
- `PUT /memories`
- `GET /memories`
- `DELETE /memories/{id}`

## Auth
```bash
export MEMU_API_KEY='<current railway MEMU key>'
# Use header: X-MemU-Key: $MEMU_API_KEY
```

## Write payload
```json
{
  "content": "What happened and why it matters",
  "metadata": {
    "agent": "winnie",
    "source": "cron",
    "tags": ["coordination", "decision"],
    "timestamp": "2026-02-23T20:00:00Z",
    "confidence": "high",
    "supersedes": null,
    "expires": null
  }
}
```

## Search payload
```json
{
  "query": "what happened",
  "k": 5,
  "metadata": { "agent": "winnie" }
}
```

## Proof Requirement (unchanged)
Include in updates:
1. memU write id (`{"ok":true,"id":...}`)
2. memU search count (`count` field)

## New Endpoints (C7 Hardening — 2026-02-27)

| Action | Method | Path | Auth | Status |
|---|---|---|---|---|
| Delete by prefix | POST | `/delete-by-prefix` | `X-MemU-Key` | ✅ Added |
| Get by ID | GET | `/{memory_id}` | `X-MemU-Key` | ✅ Added |

### Delete by prefix payload
```json
{
  "prefix": "agent-name/session",
  "confirm": "agent-name/session",
  "agent_id": "agent-name"
}
```
**Safety guards:**
- `confirm` must exactly match `prefix` (422 on mismatch)
- Only deletes rows where `metadata->>'agent'` matches `agent_id` (scope isolation)
- Optional `MEMU_DELETE_ALLOWLIST` env var restricts which agents can delete (403 if not listed)
- Matches on `metadata->>'key'` LIKE `prefix%`
