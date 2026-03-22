# Directive 2: The Cross-Document RAG Watchdog

**Status:** PENDING
**Goal:** Detect "Spec vs. Blueprint" contradictions.

## Directives for Coding Agent

1.  **Vector DB:** Implement the `pgvector` extension in Supabase.
2.  **Ingestion Pipeline:**
    *   Parse PDF Spec Books using Regex to identify standard CSI MasterFormat division headers (e.g., 'Division 03 - Concrete', 'Division 31 - Earthwork').
    *   Chunk the text strictly by these divisions.
    *   Generate embeddings.
3.  **Conflict Watchdog:**
    *   Write a 'Conflict Watchdog' background worker.
    *   When the primary agent extracts materials from the blueprint (e.g., 'concrete sidewalk'), query the vector database for Division 03 chunks related to sidewalks.
    *   Conflict Logic: If the watchdog detects a contradiction regarding material types, PSI strength, or dimensional depth between the drawing and the spec book, it must save the conflict to a `project_warnings` table.
4.  **UI:** Render a '🚨 SPEC CONTRADICTION DETECTED' widget on the UI, linked to the source documents.
