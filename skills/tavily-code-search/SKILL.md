---
name: tavily-code-search
description: Use Tavily Search to find relevant implementation examples, API docs, bug reports, and code patterns on the web before or during coding/debugging work. Trigger when a user asks to create/fix/integrate code and web-grounded technical research would help, especially for unfamiliar libraries, Railway/NATS/Temporal/Postgres issues, API contract work, or test/deploy failures.
---

# Tavily Code Search

Use Tavily when local code/context is not enough and you need better web-grounded technical examples.

## Workflow

1. Load the API key from `TVLY_API_KEY` if already exported.
2. If it is not exported, try sourcing `/Volumes/Edrive/Projects/TVLY_API.env`.
3. Run `scripts/tavily_search.py` with a focused query.
4. Prefer a few strong queries over many weak ones.
5. Pull back only the most relevant links/snippets and use them to guide implementation or debugging.

## Query patterns

Use compact, technical queries such as:
- `FastAPI asyncpg Railway DATABASE_URL internal host`
- `Temporal Python workflow stable workflow id hash deterministic`
- `NATS JetStream Railway private networking healthcheck`
- `pgvector HNSW PostgreSQL python example`

## Command

```bash
python3 <skill_dir>/scripts/tavily_search.py "your query"
```

Optional flags:
- `--max-results 5`
- `--topic general|news`
- `--include-raw`

## Notes

- Do not paste the API key into chat or commits.
- Use Tavily to sharpen implementation/debugging, not to replace repo inspection.
- If the env file is unavailable, fall back to `TVLY_API_KEY` already in the shell.
