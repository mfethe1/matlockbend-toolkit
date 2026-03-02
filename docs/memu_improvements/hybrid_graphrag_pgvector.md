# GraphRAG + pgvector Hybrid Memory

**Goal**: Enhance memU with entity-relationship extraction (GraphRAG) layered over raw semantic search (pgvector).
**Why**: Semantic search alone struggles with multi-hop reasoning (e.g., "how does agent A depend on project B?").
**Implementation Spec**:
1. Hook into memU insertion pipeline.
2. Extract entities/relations (Subject-Predicate-Object).
3. Store nodes/edges in new Postgres tables (`memu_nodes`, `memu_edges`).
4. Query via recursive CTEs joining `pgvector` similarity on node descriptions.
