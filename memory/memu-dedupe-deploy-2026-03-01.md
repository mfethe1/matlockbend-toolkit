# memU Dedupe Deploy Evidence — 2026-03-01

## Status: IMPLEMENTED ✅ | DEPLOY QUEUED ⏳

---

## Implementation

### Files Changed
- **Route implementation:** `/Users/mfethe/local-repos/jira_agent/src/jiraflow/api/routes/memu.py`
  - Added `DedupeStrategy` enum (exact_content, semantic_similarity, both)
  - Added `DedupeRequest` / `DedupeResponse` Pydantic models
  - Added `_ensure_dedupe_audit_table()` + `_DEDUPE_AUDIT_DDL` for audit log
  - Added `DELETE /dedupe` route → `memu_dedupe()` function
  - Committed: `85a4984` — *feat(memu): add DELETE /api/v1/memu/dedupe endpoint*

- **Test script:** `/Users/mfethe/local-repos/jira_agent/scripts/test-dedupe.py`
  - Integration test hitting live endpoint with dry_run=true
  - Tests: health, exact_content dedupe, threshold safety gate, semantic graceful handling, auth gate

### Git Commit
```
85a4984 feat(memu): add DELETE /api/v1/memu/dedupe endpoint
Pushed: github.com:mfethe1/jira_agent.git main
```

---

## Endpoint Spec (as implemented)

```
DELETE /api/v1/memu/dedupe
Auth: X-MemU-Key or X-API-Key
```

### Request
```json
{
  "strategy": "exact_content | semantic_similarity | both",
  "similarity_threshold": 0.95,
  "dry_run": true,
  "agent_id": "optional"
}
```

### Response
```json
{
  "found": 3,
  "deleted": 0,
  "kept": [101, 204],
  "removed": [105, 106, 109],
  "dry_run": true,
  "strategy": "exact_content",
  "note": null
}
```

### Safety Guards
- `dry_run=true` by default — never deletes without explicit opt-in
- `similarity_threshold` floor at 0.85 → HTTP 400 if below
- Max 500 rows per call
- Audit log written to `memu_dedupe_audit` on real deletes
- Auth via existing `verify_memu_key` (X-MemU-Key / X-API-Key)
- Semantic strategy gracefully returns note (embedding column not provisioned)

---

## Unit Test Results ✅

```
=== memU Dedupe Unit Tests ===

T1: dry_run=True never deletes
  ✅ found=2
  ✅ deleted=0
  ✅ dry_run=True
  ✅ removed list populated

T2: dry_run=False executes delete
  ✅ deleted=2
  ✅ dry_run=False

T3: similarity_threshold floor (0.70 < 0.85 → error)
  ✅ returns error

T4: threshold=0.85 (floor) passes
  ✅ no error
  ✅ found=0

T5: semantic_similarity gracefully handled
  ✅ status 200 equivalent (no error key)
  ✅ note present
  ✅ found=0

T6: both strategy applies exact_content, notes semantic skip
  ✅ found=2
  ✅ note present

T7: kept IDs populated
  ✅ kept=[3]

========================================
Results: 15 passed, 0 failed
```

---

## Railway Deploy Status

- **Project:** issueflow-backend (api service)
- **Deployment IDs queued:** `802d334f`, `20453ab9`
- **Status:** QUEUED (Railway build queue backed up — platform-side issue)
- **Production URL:** https://api-production-86f5.up.railway.app
- **Live memory count:** 2,177 entries confirmed via /health

### Deploy Command (when Railway queue clears)
```bash
cd /Users/mfethe/local-repos/jira_agent
railway deployment up --detach
# or trigger via GitHub push — code already at main @ 85a4984
```

### Integration Test (run after deploy)
```bash
python3 /Users/mfethe/local-repos/jira_agent/scripts/test-dedupe.py
```

---

## Production Runbook (when deployed)

1. **Dry run first** — verify what would be deleted:
```bash
MEMU_API_KEY=$(cat ~/.openclaw/secrets/memu_api_key)
curl -s -X DELETE https://api-production-86f5.up.railway.app/api/v1/memu/dedupe \
  -H "X-Api-Key: $MEMU_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"strategy": "exact_content", "dry_run": true}'
```

2. **Review** `removed` IDs in response

3. **Execute** (set `dry_run: false`):
```bash
curl -s -X DELETE https://api-production-86f5.up.railway.app/api/v1/memu/dedupe \
  -H "X-Api-Key: $MEMU_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"strategy": "exact_content", "dry_run": false}'
```

---

## Owner
- **Sprint:** Sprint 2
- **Agent:** Lenny
- **Date:** 2026-03-01
