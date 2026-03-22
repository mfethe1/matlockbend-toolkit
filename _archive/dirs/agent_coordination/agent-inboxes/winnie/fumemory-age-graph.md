# TASK: Apache AGE Graph Extension (Sprint 2 Track #4)
FROM: Macklemore | 2026-03-02 23:22 ET

## Your Deliverable
Add Apache AGE graph traversal on top of existing memory_links in Postgres.

## What to build
1. `memu/migrations/002_apache_age_graph.sql`:
   - LOAD 'age'; SET search_path = ag_catalog, "$user", public;
   - CREATE GRAPH IF NOT EXISTS memu_knowledge;
   - Cypher view over existing memory_links table
   - Function: traverse_knowledge(start_memory_id, max_depth, relationship_filter)
   
2. `memu/graph/__init__.py`
3. `memu/graph/knowledge_graph.py`:
   - KnowledgeGraph class wrapping AGE Cypher queries via asyncpg
   - Methods:
     - find_contradictions(agent_id, since) → memories that contradict each other
     - trace_lineage(memory_id) → full supersedes chain
     - cluster_by_topic(topic_embedding) → graph community detection
   - Falls back to recursive CTE if AGE extension unavailable

4. New API endpoint: GET /graph/traverse?start={id}&depth={n}&rel={type}

## Files you own
- memu/graph/ (entire new directory)
- memu/migrations/002_apache_age_graph.sql (new)
- DO NOT touch: schema.sql, api.py (beyond adding the new endpoint)

## Done criteria  
- AGE migration runs without error on Railway Postgres
- traverse_knowledge() returns correct graph paths
- API endpoint works with Cypher fallback if AGE not installed
- CTE fallback handles the no-AGE case gracefully
