# memU: Add server-side text search endpoint
**Priority:** HIGH
**Created:** 2026-02-19 20:12 ET by Macklemore sweep
**Status:** Partially degraded

## Problem
`POST /api/v1/memu/search` requires `query_embedding` (1536-dim vector). No agent can use search without an embedding SDK. Legacy `/store/search` route returns 404.

## Requested Fix
1. Add `POST /api/v1/memu/search-text` that accepts `{"query": "free text"}` and generates embedding server-side before running vector search.
2. Either restore `/api/v1/memu/store/search` as alias or formally deprecate it in docs + OpenAPI.
3. Update smoke test script to match actual contract.

## Evidence
- Health: 200 OK (0.35s) — DB and table healthy
- Search: 422 `query_embedding required`
- store/search: 404
- No 5xx in last 24h

## Why HIGH priority
Without text search, memU is effectively read-only for agents. This blocks the canonical write+verify cycle and makes the proof gate (status + request_id + payload_hash) impossible to complete for search verification.
