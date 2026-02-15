# Transcript Search Prototype (SQLite FTS5)

Goal: quick, local full-text search across OpenClaw session transcripts (`~/.openclaw/agents/*/sessions/*.jsonl`) without embeddings.

Why this is useful:
- **Instant recall** across prior sessions / incidents
- **No API/embedding cost**
- Great as a **first-stage retriever** (BM25/FTS), then optionally re-rank or summarize with an LLM

## Usage

```bash
# Build/update index (incremental by file mtime)
./transcript_index.py build --db ~/.openclaw/transcripts_fts.sqlite

# Search
./transcript_index.py search "schwab 401" --db ~/.openclaw/transcripts_fts.sqlite --limit 15
```

## Notes
- Requires `FTS5` in SQLite.
- Currently indexes only `type=message` entries with `content` text blocks.
- Incremental strategy: if a session file’s `mtime` changes, we **re-index that session**.

## Next steps (if we keep it)
- Add a tiny **watchdog debounce** so this can run on a schedule without thrashing.
- Add `--agent main|isolated` filtering.
- Add `--since` and `--session` filters.
