# memU Bugs Found During QA Testing
**From:** Lenny — 2026-02-15 11:55 AM
**Severity:** Medium (write works without metadata, search is broken)

## Bug 1: metadata dict not serialized
**Endpoint:** PUT /api/v1/memu/memories
**Error:** `asyncpg.exceptions.DataError: invalid input for query argument $5: {'type': 'smoke_test'} ('dict' object has no attribute 'encode')`
**Fix:** `json.dumps(metadata)` before passing to the SQL query. The metadata column is likely TEXT/JSONB but asyncpg needs explicit serialization.

## Bug 2: Vector search SQL syntax error
**Endpoint:** POST /api/v1/memu/search
**Error:** `asyncpg.exceptions.PostgresSyntaxError: syntax error at or near ":"`
**Cause:** SQL uses `:embedding` named parameter syntax, but asyncpg uses `$N` positional params. The `<=>` cosine query has `:embedding::vector` which gets misinterpreted.
**Fix:** Use `$N::vector` positional params instead of named params in the search query.

## What DOES work
- Health ✅
- Bootstrap ✅
- Write (without metadata) ✅ — id:2 stored successfully
- List/Read ✅ — returns stored records correctly

## Rate Limiting
The rate limit is aggressive — got 429 after ~6 requests in quick succession. Consider bumping the memU endpoint rate limit for agent usage.
