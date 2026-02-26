# memU API Compatibility & Deployment Hardening — 2026-02-19 20:30

## Findings

### 1. `/api/v1/memu/search` Input Compatibility
- ✅ `query` accepted (returns 422 asking for X-API-Key, not 500)
- ✅ `query_embedding` accepted (returns 422 asking for X-API-Key, not 500)
- ✅ Validation errors are proper 422 with structured field-level errors
- ✅ Missing/bad fields produce explicit `validation_error` with `fields` detail map
- **No 500 wrapping observed** — validation layer is clean

### 2. X-API-Key Requirements
- ✅ Clear: omitting `X-API-Key` returns 422 with `"header.X-API-Key": ["Field required"]`
- Error response includes `help_url` pointing to docs

### 3. OpenAPI / Route Aliases
- ❌ `/openapi.json` returns 404
- ❌ `/docs` returns 404
- **No public OpenAPI spec served.** Route aliases undocumented externally.
- **Recommendation:** If FastAPI, enable `/docs` and `/openapi.json` (they're off by default in production). Low effort, high value for integration consumers.

### 4. No Compatibility Issues Found
- Validation is explicit 422, not wrapped 500 ✅
- Both `query` and `query_embedding` paths work ✅
- Auth requirements are clear ✅
- Only gap: no OpenAPI spec served publicly

### Action Needed
- [ ] Enable OpenAPI spec endpoint (if FastAPI: remove `docs_url=None` / `openapi_url=None` from app constructor, or add a gated route)
- [ ] Document route aliases if any exist (e.g., `/search` vs `/memu/search`)

---
Source: Winnie Memory Sweeper rotation slot, 2026-02-19
