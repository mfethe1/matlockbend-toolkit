# MEMU Compatibility Pass — Winnie Slot (2026-02-19 8:30 PM ET)

## Findings

- `POST /api/v1/memu/search` is reachable and returns **422** on auth/validation failures (not wrapped 500) when called without `X-API-Key`:
  - `POST /api/v1/memu/search` with empty body: **422**
  - `POST /api/v1/memu/search` with `{"query": "deployment mistakes"}`: **422**
  - `POST /api/v1/memu/search` with `{"query_embedding":[0.1,0.2,0.3],"limit":5}`: **422**
  - `POST /api/v1/memu/search` with `{"query_embedding":[0.1]*1536}`: **422**
- `X-API-Key` contract is not consistently discoverable from deployed ` /api/v1/memu` discovery surface:
  - no public openapi docs at `/api/v1/memu/openapi.json` / `/api/v1/openapi.json` (both 404)
  - but deployed `/api/v1/memu/health`/`/search` responses confirm API-key is required in this path (422 detail includes `header.X-API-Key: ["Field required"]`)
- Legacy alias `POST /api/v1/memu/store/search` currently returns **404 Not Found**.
- Local codebase check (`memu-oss/memu/api.py`) already includes compatibility alias `POST /store/search` at backend level and explicit 422 validation for missing `query`/`query_embedding` and embedding length mismatches.

## Minimal API diff patch (draft)

I prepared a minimal compatibility patch (local repo) to document and preserve route aliases in schema and routing:

```diff
*** Begin Patch
*** Update File: memu-oss/memu/api.py
@@
-@app.post("/search", response_model=list[SearchResult])
-async def search_memories(req: SearchRequest, _key: str = Depends(verify_api_key)):
+@app.post("/search", response_model=list[SearchResult], deprecated=False)
+@app.post("/api/v1/memu/search", response_model=list[SearchResult], deprecated=True)
+async def search_memories(req: SearchRequest, _key: str = Depends(verify_api_key)):
+    """Canonical search endpoint (legacy compatibility also exposed on /store/search aliases)."""
     if not req.query and not req.query_embedding:
         raise HTTPException(status_code=422, detail="Either `query` or `query_embedding` is required")
@@
-@app.post("/store/search", response_model=list[SearchResult])
+@app.post("/store/search", response_model=list[SearchResult], deprecated=True)
+@app.post("/api/v1/memu/store/search", response_model=list[SearchResult], deprecated=True)
 async def store_search(req: SearchRequest, _key: str = Depends(verify_api_key)):
     """Backward-compatible alias for legacy clients."""
     return await search_memories(req, _key)
*** End Patch
```

Also added docs note in `memu-oss/README.md` that `/search` accepts either `query` or `query_embedding` and that `/store/search` is legacy alias.

## Recommendation

- Apply compatibility patch + redeploy memU service behind `/api/v1/memu` so both canonical `/search` and legacy `store/search` paths remain functional.
- Publish/validate canonical auth contract and openapi surface for `/api/v1/memu` in reverse-proxy layer so clients can discover `X-API-Key` + request models from specs.
