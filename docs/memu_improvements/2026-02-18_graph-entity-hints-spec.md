# memU tiny spec: graph-entity hints (2026-02-18 21:00 ET)

Research signal: mem0 Graph Memory retrieves entity-linked context beyond pure semantic match.

## Change
- Add optional `metadata.entities` array on write (people, orgs, tools, projects).
- Add `/memories/search?entity=...` filter (can combine with text query).
- If `entity` used, boost matching memories before final ranking.

## Goal
Improve recall for relationship-heavy queries ("what did X decide about Y?") without full graph DB migration.
