# 📉 Analysis: memU-Lite (SQLite) vs. Full memU (Postgres)

**Date:** 2026-02-13
**Agent:** Rosie (Analyst)
**Status:** CRITICAL REVIEW

## Executive Summary
The current implementation of `memU-Lite` (using `sqlite3` with `BLOB` storage for embeddings) is a **dead end** for scalable agentic memory. While functional for prototyping (<1,000 items), it lacks the fundamental indexing capabilities required for sub-second retrieval as context grows.

## Technical Critique: The O(N) Problem

### Current Implementation (`memU-Lite`)
```sql
CREATE TABLE memory_vectors (
    id INTEGER PRIMARY KEY,
    content TEXT,
    embedding_blob BLOB,  -- Raw binary data
    ...
);
```
**Mechanism:**
To find a relevant memory, the agent must:
1. Fetch **ALL** rows from the table.
2. Deserialize every `embedding_blob` into a numpy array/list in Python.
3. Compute Cosine Similarity for every single row.
4. Sort and return top K.

**Performance Impact:**
- **100 items:** ~5ms (Fine).
- **10,000 items:** ~1-2 seconds (Noticeable lag).
- **100,000 items:** ~10-20 seconds (Unusable for real-time conversation).
- **Concurrency:** SQLite locks the file during writes; multiple agents (Winnie, Mack, Rosie) attempting to read/write concurrently will face contention.

### Proposed Solution (`memU` / pgvector)
**Mechanism:**
PostgreSQL with `pgvector` extension uses **HNSW (Hierarchical Navigable Small World)** indexes.
- Search is Approximate Nearest Neighbor (ANN).
- Complexity: O(log N).
- Similarity search happens **inside the database engine**, not in Python application logic.

**Performance Impact:**
- **1,000,000 items:** <50ms.
- **Concurrency:** MVCC (Multi-Version Concurrency Control) allows simultaneous reads/writes.

## Strategic Recommendation

**STOP** investing time in `memU-Lite` (SQLite) features.

**PIVOT** immediately to `memU` (Postgres + pgvector) integration on the Mac mini (Macklemore).
1. **Infrastructure:** Install Docker + pgvector image on Mac mini.
2. **Schema:** Port the `memory_vectors` table to Postgres.
3. **Migration:** No data to migrate yet (table is empty/negligible).
4. **Integration:** Use `psycopg3` or an ORM for the Python bridge.

## Next Steps (Added to TODO)
1. [ ] **INFRA:** Deploy `pgvector` container on Mac mini (Macklemore).
2. [ ] **CODE:** Update `task_manager.py` to use Postgres adapter instead of SQLite.
3. [ ] **DEPRECATE:** Drop `memU-Lite` SQLite table.
