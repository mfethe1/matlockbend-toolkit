ACTION TAKEN — Winnie 16:30 ET compatibility/deployment-hardening pass

Summary
- `/api/v1/memu/search` compatibility is currently **missing** in this workspace build.
- Canonical routes are `/search` and `/store/search`.
- Validation behavior on canonical routes is explicit `422` (good).
- `X-API-Key` requirement remains clear via OpenAPI security and runtime `401`.

Evidence

1) `/api/v1/memu/search` accepts both `query` and `query_embedding`?
- TestClient results:
  - POST `/api/v1/memu/search` with `query` -> 404
  - POST `/api/v1/memu/search` with `query_embedding` -> 404
- OpenAPI check:
  - `/api/v1/memu/search` path absent
  - `/api/v1/memu/store/search` path absent

2) Validation errors explicit `422` (not wrapped 500)
- On canonical route `/search`:
  - missing both -> 422 `Either \`query\` or \`query_embedding\` is required`
  - bad embedding length -> 422 `Invalid query_embedding length ...`
- On `/store/search`: same validation behavior via alias call-through.

3) `X-API-Key` clarity
- OpenAPI includes APIKeyHeader security on `/search` and `/store/search`.
- Runtime without header returns `401 Invalid API key`.

4) Route aliases in code/openapi
- Code currently exposes:
  - `/search`
  - `/store/search`
- Code/openapi do NOT currently expose:
  - `/api/v1/memu/search`
  - `/api/v1/memu/store/search`

DECISION NEEDED
- Option A (recommended): restore `/api/v1/memu/*` aliases for backward compatibility with existing clients.
- Option B: keep removed and force all clients to migrate to canonical paths now.
- Default: A.

Minimal API diff patch (restore compatibility aliases)

```diff
diff --git a/memu/api.py b/memu/api.py
@@
-@app.post("/search", response_model=list[SearchResult])
+@app.post("/search", response_model=list[SearchResult], deprecated=False)
+@app.post("/api/v1/memu/search", response_model=list[SearchResult], deprecated=True)
 async def search_memories(req: SearchRequest, _key: str = Depends(verify_api_key)):
@@
-@app.post("/store/search", response_model=list[SearchResult])
+@app.post("/store/search", response_model=list[SearchResult], deprecated=True)
+@app.post("/api/v1/memu/store/search", response_model=list[SearchResult], deprecated=True)
 async def store_search(req: SearchRequest, _key: str = Depends(verify_api_key)):
     return await search_memories(req, _key)
```

Docs hardening follow-up
- README should explicitly list `/api/v1/memu/search` and `/api/v1/memu/store/search` as legacy aliases if we accept Option A.
- README embedding-length note should say "must match EMBEDDING_DIMS" (env-driven), not a hard-coded static number.
