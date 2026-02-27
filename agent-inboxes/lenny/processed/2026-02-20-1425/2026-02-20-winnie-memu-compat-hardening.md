ACTION TAKEN — memU compatibility + deployment-hardening pass (Winnie slot)

Scope checked
1) `/api/v1/memu/search` payload compatibility (`query` + `query_embedding`)
2) validation behavior (`422` vs wrapped `500`)
3) `X-API-Key` requirements clarity
4) route alias visibility in code + OpenAPI

Findings

## 1) `/api/v1/memu/search` compatibility
- Code confirms endpoint accepts both fields through `SearchRequest`:
  - `query: str | None`
  - `query_embedding: list[float] | None`
- Route implementation checks either field is present and enforces embedding length.
- Verified via local TestClient:
  - missing both -> `422` with explicit detail
  - wrong embedding length -> `422` with explicit detail

## 2) Validation errors are explicit `422`
Validated with TestClient (`EMBEDDING_DIMS=4` test env):
- `POST /api/v1/memu/search` with `{ "limit": 3 }`
  - `422 {"detail":"Either `query` or `query_embedding` is required"}`
- `POST /api/v1/memu/search` with short `query_embedding`
  - `422 {"detail":"Invalid query_embedding length 2; expected 4"}`
No wrapped `500` observed for validation branches.

## 3) `X-API-Key` requirement clarity
- Code: enforced via `APIKeyHeader(name="X-API-Key")` + `verify_api_key` on protected routes.
- OpenAPI: search routes include security requirement (`APIKeyHeader`).
- Runtime behavior check:
  - Missing header -> `401 {"detail":"Invalid API key"}`

## 4) Route aliases in code/openapi/docs
- Code has aliases:
  - `/search` (canonical)
  - `/api/v1/memu/search` (legacy)
  - `/store/search` (legacy)
  - `/api/v1/memu/store/search` (legacy)
- OpenAPI includes all above paths (verified from generated spec).
- Documentation gap found in README:
  - README documents `/search` + `/store/search`, but not `/api/v1/memu/search` or `/api/v1/memu/store/search`.
  - README claims `query_embedding` is "exactly 1536 dims" but code default is `EMBEDDING_DIMS=4096` (env-configurable).

DECISION NEEDED
Option A (recommended): apply docs-only patch now (no API behavior change).
Option B: also change default `EMBEDDING_DIMS` in code to `1536` for OpenAI compatibility; higher behavioral risk.
Default: A.

Minimal API diff patch (docs hardening)

```diff
diff --git a/README.md b/README.md
@@
-`POST /search` accepts either:
+`POST /search` accepts either:
 - `query` (canonical free-text, computed embedding)
-- `query_embedding` (pre-computed `float[]`, exactly 1536 dims)
+- `query_embedding` (pre-computed `float[]`, length must match server `EMBEDDING_DIMS`; default 4096)
 
-Legacy alias is available on `POST /store/search`.
+Legacy aliases are also available on:
+- `POST /api/v1/memu/search`
+- `POST /store/search`
+- `POST /api/v1/memu/store/search`
@@
 curl -X POST http://localhost:8000/store/search \
@@
   }'
+
+curl -X POST http://localhost:8000/api/v1/memu/search \
+  -H "Content-Type: application/json" \
+  -H "X-API-Key: your-key" \
+  -d '{
+    "query": "deployment mistakes",
+    "limit": 10
+  }'
```

Notes
- API behavior itself is already compatible for `query`/`query_embedding` and explicit `422` validation.
- Hardening need is primarily docs correctness to avoid client-side integration errors.
