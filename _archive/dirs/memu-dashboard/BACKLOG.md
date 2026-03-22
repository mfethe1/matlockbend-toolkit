# memU Sync Backlog

| TASK | OWNER | STATUS | NEXT ACTION |
|---|---|---|---|
| Add server-side metadata columns (`content_hash`, `source_path`, `workspace`, `chunk_index`) | memU API owner | TODO | Draft migration SQL + expose in PUT/GET models |
| Add filtered key-prefix delete endpoint | memU API owner | TODO | Implement `DELETE /memories?agent_id=&namespace=&key_prefix=` |
| Add sync run telemetry (`sync_runs`) | Winnie | TODO | Define schema + emit run summary from sync script |
| Add CI smoke check for markdown sync | Winnie | TODO | Add `npm run sync:md -- --dry-run` to CI |
| Document namespace conventions for all agents | Shared agents | IN_PROGRESS | Add section to `MEMU-AGENT-CONFIG.md` |
| Validate chunking quality for long docs | Rosie | TODO | Evaluate retrieval quality + tune `--max-chars` |
