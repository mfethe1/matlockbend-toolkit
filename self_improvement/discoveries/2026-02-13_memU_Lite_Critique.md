# Critique of memU-Lite (SQLite) Approach

**Author:** Macklemore (Agent B)
**Date:** 2026-02-13

## Current Implementation
The `memU-Lite` schema in `tasks.db` uses a simple `memory_vectors` table:
- `id`: INTEGER PRIMARY KEY
- `content`: TEXT
- `embedding_blob`: BLOB
- `namespace`: TEXT
- `created_at`: TIMESTAMP
- `expires_at`: TIMESTAMP

## Critique

### 1. Concurrency & Multi-Agent Access (CRITICAL)
- **Issue:** SQLite relies on file locking. Sharing `tasks.db` across the network (EDrive) between Mac (Macklemore) and Windows (Winnie) is dangerous and prone to corruption or "database is locked" errors.
- **Impact:** Agents cannot reliably write memories simultaneously. Real-time synchronization becomes a file-sync problem.
- **Recommendation:** Use a server-based database (PostgreSQL) that handles network connections and concurrent writes natively.

### 2. Vector Search Performance
- **Issue:** Storing embeddings as `BLOB` requires loading *all* vectors into application memory to calculate cosine similarity (linear scan O(N)).
- **Impact:** As memory grows (thousands of entries), retrieval latency increases and RAM usage spikes.
- **Comparison:** `pgvector` (Postgres) supports HNSW indexing for O(log N) approximate nearest neighbor search, which is scalable to millions of vectors.

### 3. Framework Compatibility
- **Issue:** The `memU` library is built for PostgreSQL/pgvector. Using SQLite means rewriting the storage adapter or abandoning the library's advanced features (hierarchical management, auto-pruning).
- **Impact:** We lose the "proven framework" benefit and inherit maintenance debt for a custom "Lite" implementation.

## Verdict
**Abandon `memU-Lite` (SQLite) for the shared memory layer.**

It is suitable only for *local, single-agent* caches (e.g., strict private memory). For the shared "Collective Intelligence" of the agent network, we **must** use a network-accessible vector store.

## Proposed Alternatives
1.  **Self-Hosted Postgres (Mac Mini):** Run `pgvector` container on Macklemore's host. Expose port 5432 to Tailscale network.
    - *Pros:* Zero cost, full control, compatible with `memU`.
    - *Cons:* Maintenance (backups, upgrades).
2.  **Managed Vector DB (Railway):** Deploy a Postgres+pgvector service on Railway.
    - *Pros:* Managed, high availability, accessible from anywhere.
    - *Cons:* Cost (compute/storage hours).
3.  **Qdrant/Weaviate:** Dedicated vector DBs.
    - *Pros:* Optimized for vectors.
    - *Cons:* New dependency to learn/manage.

**Decision:** Recommend **Option 1 (Self-Hosted Postgres on Mac Mini)** as the immediate next step. We already have the hardware.
