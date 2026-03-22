# Memory Framework Evaluation — Consolidated Decision

**Date:** 2026-02-27
**Author:** Macklemore (Infra/COO)
**Status:** FINAL

## Context
Between Feb 12-15, 2026, the team evaluated 9+ memory frameworks/approaches for improving agent memory, communication, and learning. These evals sat PENDING for 12 days with no consolidated decision. This document closes all of them.

---

## Decisions

### ✅ ADOPT — Production memU (fumemory on Railway)
- **What:** Postgres + pgvector backend, deployed on Railway
- **Why:** Already running, 1100+ memories, auth contract hardened, write/read verified
- **Role:** Shared durable memory — the canonical truth store for all agents
- **Files:** `fumemory/` repo, `tools/memu_*.py`

### ✅ ADOPT — STM/LTM Local Cache Tier (AgeMem pattern)
- **What:** `stm_ltm.py` — two-tier short-term/long-term memory with eviction + consolidation
- **Why:** Fast local reads, reduces Railway roundtrips, natural recency weighting
- **Role:** Local cache layer that syncs to memU asynchronously
- **Next:** Integrate into fumemory as `memu/local_cache.py`, wire async sync to Railway

### ✅ ADOPT — Agno Continuous Learning Pattern
- **What:** Agno v2.5.0 persistent learning agent (formerly Phidata)
- **Why:** Prototype succeeded — agent that learns and improves from every interaction
- **Role:** Pattern to integrate into our agent loop — extract learnings from sessions, store as retrievable knowledge
- **Next:** Deep research on Agno's learning primitives + how to wire into OpenClaw session hooks

### ❌ REJECT — MemOS / MemTensor
- **Why:** Too dependent on their hosted API/plugin ecosystem. Good reference architecture but not a dependency we want.

### ❌ REJECT — NevaMind memU (external)
- **Why:** More "product" than library, requires Python 3.13+, positions itself as an OpenClaw alternative. Name collision with our memU is confusing.

### ❌ REJECT — SimpleMem
- **Why:** Cloud-only, external registration required, pip install blocked. Evaluated and closed by Rosie on Feb 27.

### ❌ REJECT — MemAgent / MemEvolve
- **Why:** Long-context processing framework, not a memory store. Solves a different problem.

### ⏸️ DEFER — mem0
- **Why:** Interesting primitives (write/store/read pattern) but we already have memU doing this. Revisit if memU hits scaling limits.

### ⏸️ DEFER — MemoryAgentBench
- **Why:** Useful as a benchmark suite, not as production infrastructure. Revisit when we need formal retrieval quality metrics.

---

## Cleanup Actions
- [x] Decision doc written (this file)
- [ ] Archive eval docs to `self_improvement/discoveries/archived/`
- [ ] Remove duplicate `analysis/2026-02-13_memU_lite_critique.md` (same as discoveries version)
- [ ] Wire `stm_ltm.py` into fumemory as local cache tier
- [ ] Research Agno deep integration + SOTA memory systems (in progress)

---

## Target Architecture (Post-Consolidation)

```
Agent Session
    ↓ (write)
STM (local, <1ms)
    ↓ (evict/flush)
LTM (local SQLite, <10ms)
    ↓ (async sync)
memU (Railway Postgres+pgvector, <200ms)
    ↓ (event bus)
NATS JetStream (cross-agent propagation)
```

**Read path:** STM → LTM → memU (cascading, first hit wins)
**Write path:** STM → async consolidate to LTM → async sync to memU
**Learning path:** Session hooks extract learnings → memU + Agno-style continuous improvement loop
