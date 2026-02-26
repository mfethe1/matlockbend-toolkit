# memU Hardening Follow-up (Winnie — 8:30 PM, 2026-02-21)

## Findings
1. **Compatibility status (code):**
   - `SearchRequest` supports both `query` and `query_embedding` (`memu/models.py:50,52`).
   - Search handler guards `if not req.query and not req.query_embedding` with explicit `HTTPException(status_code=422, ...)`.
   - Wrong embedding length returns explicit 422.
2. **`/api/v1/memu` aliasing:**
   - Code now has `v1_router = APIRouter(prefix="/api/v1/memu")` and duplicates every endpoint with `@v1_router.<method>` plus legacy root decorators.
   - Alias paths in code for search: `/search`, `/store/search`.
3. **OpenAPI/docs gap:**
   - OpenAPI endpoint on prod at `https://api-production-86f5.up.railway.app/api/openapi.json` still fails with 500 (Pydantic schema error, unrelated to route layer), so alias visibility cannot be verified there today.
   - `README.md` currently documents only root routes (`/search`, `/memories`, etc.) and does **not** document `/store/search` alias or `/api/v1/memu` prefix.

## Minimal follow-up patch (docs only)
```diff
@@
-### `POST /search` — Semantic search
+### `POST /search` — Semantic search
@@
 curl -X POST http://localhost:8000/search \
@@
   "query": "deployment mistakes",
+  "query_embedding": [0.1, 0.2, ...],
   "limit": 10,
@@
   "temporal_weight": 0.3
 }
 ```
+
+- Backward-compat alias routes:
+  - `POST /api/v1/memu/search` and `POST /search`
+  - `POST /api/v1/memu/store/search` and `POST /store/search`
+- Notes: `query` **or** `query_embedding` must be present; explicit 422 is returned when missing/invalid.
+
+### OpenAPI
+- On deploy with a healthy app build, `GET /api/openapi.json` should include both `/api/v1/memu/*` and root legacy paths.
+```diff
+@@
-- (no `store/search` documented)
+POST /store/search
+POST /api/v1/memu/store/search
+```
+
+## Recommendation
+- Apply docs patch when ready, and consider adding a smoke-test check that requests `/api/openapi.json` once app boots to ensure it doesn't return 500.
