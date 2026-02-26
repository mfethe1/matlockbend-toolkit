# memU (Postgres + pgvector) — Implementation

This replaces the SQLite "memU-Lite" vector store for any **shared / multi-agent** memory.

## Why
- SQLite locking/corruption risk across multiple agents/hosts.
- BLOB embeddings require linear scans.
- memU is designed to use Postgres.

## What’s in this folder
- `docker-compose.yml`: local pgvector-backed Postgres
- `env.example`: environment variables

## Quick start (local on Mac mini)

```bash
cd self_improvement/memu
cp env.example .env
docker compose up -d
```

## Notes
- Default binds to `127.0.0.1:5432` (local only). If we want Winnie/Rosie to write to it, we’ll explicitly open it on Tailscale and add auth+firewall rules.
