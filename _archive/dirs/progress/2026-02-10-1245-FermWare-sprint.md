# FermWare 15-minute sprint — 2026-02-10 12:45 (ET)

## Goal
Reduce load + latency of frequent readiness probes by caching `/health/ready` results briefly.

## What I changed
- Implemented a short TTL cache for `GET /health/ready` in `backend/main.py`.
  - Default TTL: `10s` (configurable via `READINESS_CACHE_TTL_SECONDS`)
  - Added an `asyncio.Lock` to prevent “stampede” behavior when multiple probes hit simultaneously.
  - Caches both response content and status code.

## Why this matters
`/health/ready` performs:
- a DB ping (`SELECT 1`)
- an Ollama models check

In environments where health endpoints are polled frequently (K8s, load balancers), this avoids unnecessary repeated work and reduces baseline noise/latency.

## Validation
- `python3 -m py_compile backend/main.py`

## Commit
- `922c704` — Cache /health/ready results to reduce probe load
