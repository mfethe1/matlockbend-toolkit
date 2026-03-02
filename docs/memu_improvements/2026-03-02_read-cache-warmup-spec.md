# memU Read-Cache Warmup Spec
**Date:** 2026-03-02

## Problem
Every agent session cold-starts with no cached vectors; first searches hit Postgres with full scan latency.

## Proposal: Session Warmup Preload
On agent boot, preload top-K (K=20) most-recently-written memories per active namespace into an in-process LRU cache. Subsequent searches within the same session check the cache first before hitting Postgres.

## Implementation
1. Add `GET /namespaces/{ns}/recent?limit=20` endpoint.
2. On session init, agent calls this for namespaces: `memory-research`, `agent-coordination`, `jiraflow`.
3. Cache stored in session context dict; TTL = session lifetime.

## Expected Gain
- Reduce repeated search latency by ~60% for common lookups.
- No schema changes required; pure read-path optimization.

## Owner
Macklemore (infra)
