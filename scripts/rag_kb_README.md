# RAG Knowledge Base (`rag_kb.py`)

A single-file Python CLI that ingests external content into a SQLite-backed local RAG store.

## Capabilities implemented

1. **Ingestion pipeline**
   - Accept URLs (articles, tweets/X, YouTube, PDFs)
   - Only accepts `http`/`https` URLs
   - Fetches by source type:
     - Article: generic HTML page parse
     - Tweet: Twitter/X oEmbed (fallback HTML scrape)
     - YouTube: YouTube oEmbed + optional transcript fallback
     - PDF: stream download + PyPDF2 extraction
   - Sanitization:
     - deterministic regex scrub for injection patterns
     - optional semantic attack scan using local embedding model examples
   - Deterministic chunking + local embeddings
   - SQLite storage (`kb.sqlite`) with source/chunk metadata
   - Ingestion lock with stale PID cleanup

2. **Cross-posting**
   - Optional Slack webhook posting after ingest (`--cross-post`)
   - Summary output includes sanitized tracking-clean URLs and short summary only

3. **Query engine**
   - Semantic search via cosine similarity over stored embeddings
   - Filter by `--source-type`, `--tag`, date range
   - configurable `--limit` and `--threshold`

4. **Preflight checks**
   - `preflight` checks: path permissions, DB existence, SQLite integrity
   - stale lock detection and cleanup

5. **Management**
   - `list` with filters
   - `delete <source_id>`
   - `bulk-ingest <file>` from URL file (`#` comments and blank lines ignored)

## Commands

```bash
# Initialize + preflight
a python3 scripts/rag_kb.py preflight

# Ingest one URL
python3 scripts/rag_kb.py ingest https://example.com/article --tag a --tag b

# Bulk ingest
python3 scripts/rag_kb.py bulk-ingest ./urls.txt --tag research

# Query
python3 scripts/rag_kb.py query "my question" --limit 5 --threshold 0.25 --source-type article

# List sources
python3 scripts/rag_kb.py list --tag research

# Delete source
python3 scripts/rag_kb.py delete 3
```

## Setup

```bash
python3 -m venv scripts/.venv
source scripts/.venv/bin/activate
pip install -r scripts/requirements-rag-kb.txt
```

Set optional Slack webhook via `KB_SLACK_WEBHOOK_URL` or `--slack-webhook`.
Set alternative embedding model via `KB_EMBEDDING_MODEL` or `--model`.
