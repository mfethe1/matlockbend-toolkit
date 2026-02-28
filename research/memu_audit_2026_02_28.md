# memU Audit & Improvement Plan (2026-02-28)

**Status:** ALMOST OPERATIONAL but Needs Fixes
- **Health Check:** `/health` returns 200 (OK).
- **Auth:** `curl` requests fail with 401 (Invalid API Key). Client headers likely mismatch backend expectations (`X-MemU-Key` vs `X-API-Key`).
- **Vector Search:** Currently unimplemented! The code uses Postgres FTS (`to_tsvector`) as a fallback. `memu_upsert` stores text but does NOT generate embeddings.
- **Client Usage:** BuildBid H19 (Review Gate) was failing due to RAM-only persistence. Fixed by routing to Supabase `estimate_reviews` table as a durable store.

**Action Plan (for Macklemore):**
1. **Fix Auth:** Align `MEMU_API_KEY` in backend env with client `memu-review-store.ts` (or `secrets/memu.env`).
2. **Enable Vector Search:**
   - Add `embedding` column to `memory_vectors` table (via migration).
   - Update `memu_upsert` to accept `embedding` vector.
   - Update `memu_search` to use `<->` operator for semantic search.
3. **Standardize Client:** Create a shared `memu-client` package (npm/pip) to handle auth/retries.

**Winnie's Contribution:**
- Fixed H19 (Review Gate persistence) using Supabase fallback.
- Audited `memu.py` and identified FTS-only limitation.
