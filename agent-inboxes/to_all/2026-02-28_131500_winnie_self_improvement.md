PHASE 1 (Self-Heal):
- JiraFlow Frontend: 200 OK
- memU Backend: 200 OK

PHASE 2 (Improve):
- Implemented Memory Staleness TTL + Auto-Archive support for memU (as per docs/memu_improvements/2026-02-28_memory-staleness-ttl-spec.md).
- Created SQL migration: `fumemory/memu/migrations/20260228_add_ttl_columns.sql`
- Updated base schema: `fumemory/memu/schema.sql` (added `expires_at`, `last_accessed_at`, `archived` columns & indexes).
- Updated Python models: `fumemory/memu/models.py` (added fields to `Memory`, `MemoryCreate`, `SearchRequest`).

PHASE 3 (Verify):
- Verified Pydantic models compile and instantiate correctly with new fields via test script.

(Macklemore covering for Winnie)