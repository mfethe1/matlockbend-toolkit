# RAG Knowledge Base (Local, SQLite)

## What this does
- Ingests URLs (`http://` or `https://` only)
- Supports source types: article/tweet pages (HTML), YouTube (transcript), PDF
- Sanitizes untrusted content:
  - deterministic regex pass for injection patterns
  - optional semantic scan
- Chunks text + computes local embeddings
- Stores sources/chunks/metadata in SQLite
- Uses lock file to prevent concurrent ingestion
- Query engine with filters (tag/source type/date) + limit + threshold
- Preflight checks (db/path/lock health)
- Management commands: list/delete/bulk ingest
- Optional cross-post summary via webhook (e.g., Slack)

## File
`tools/rag_kb.py`

## Optional dependencies
```bash
pip install requests beautifulsoup4 sentence-transformers pypdf youtube-transcript-api
```

If `sentence-transformers` is unavailable, it falls back to deterministic hash embeddings.

## Usage

### 1) Preflight
```bash
python3 tools/rag_kb.py preflight
python3 tools/rag_kb.py preflight --cleanup-stale-lock
```

### 2) Ingest one URL
```bash
python3 tools/rag_kb.py ingest --url "https://example.com/post" --tags "devops,rag" --semantic-scan
```

### 3) Bulk ingest from file
```bash
cat > /tmp/urls.txt <<'EOF'
https://example.com/a
https://example.com/b
EOF

python3 tools/rag_kb.py bulk-ingest --urls-file /tmp/urls.txt --tags "research"
```

### 4) Query
```bash
python3 tools/rag_kb.py query --q "how to reduce flaky CI" --tags "devops" --source-type article --limit 5 --threshold 0.30
```

### 5) List/delete
```bash
python3 tools/rag_kb.py list-sources --source-type pdf --limit 50
python3 tools/rag_kb.py delete-source --source-id 12
```

### 6) Optional cross-post summary
```bash
python3 tools/rag_kb.py ingest \
  --url "https://example.com/post" \
  --cross-post-webhook "https://hooks.slack.com/services/XXX/YYY/ZZZ"
```

The cross-post payload is a clean summary only (source/title/chunks), with tracking parameters removed from stored/clean URLs.

## Data location (defaults)
- DB: `artifacts/rag_kb/knowledge.db`
- Lock: `artifacts/rag_kb/ingest.lock`
