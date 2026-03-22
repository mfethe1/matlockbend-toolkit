# 2026-02-15 — Quick eval: SimpleMem vs mem0 vs MemoryAgentBench

## Why this matters
We keep re-inventing the same 3 primitives:
1) **Write** (compress/normalize), 2) **Store** (vector + metadata), 3) **Read** (plan retrieval + pack context).

These projects are relevant either as (a) a drop-in memory layer, or (b) a set of patterns to steal for OpenClaw/self-improvement loops.

---

## SimpleMem (aiming-lab/SimpleMem)
**What it is:** A memory framework focused on *semantic “lossless” compression* + intent-aware retrieval planning.

**Notable claims (per repo README):**
- 3-stage pipeline:
  - Stage 1: semantic structured compression (atomic facts, resolve corefs, absolute timestamps)
  - Stage 2: online synthesis (merge related fragments during writes to reduce redundancy)
  - Stage 3: intent-aware retrieval planning (dynamically chooses scope/query forms)
- Multi-index retrieval: semantic (dense embeddings), lexical (BM25), symbolic (metadata/time/entities)
- Recently added **cross-session memory** and also ships an **MCP server**

**Immediate takeaways / patterns worth stealing:**
- Treat memory write as a *deterministic transform* to self-contained units (coref resolution + absolute time).
- Dual/triple indexing (dense + sparse + symbolic) is a strong practical baseline.
- “Online synthesis during write” is the right antidote to fragmentation.

**Risk / integration notes:**
- Repo strongly pushes a hosted MCP endpoint; we should treat that as optional.
- The MCP README fetch via readability was mostly GitHub chrome noise; assume MCP server exists, but verify later by opening raw file.

**Recommendation:**
- **Prototype locally** (python package path) if we can run it without paid APIs.
- If it requires OpenAI judge calls / heavy eval: postpone until we can swap to Gemini/Anthropic.

Links:
- https://github.com/aiming-lab/SimpleMem
- Paper: https://arxiv.org/abs/2601.02553

---

## mem0 (mem0ai/mem0)
**What it is:** Product + open-source SDK positioning as a “universal memory layer” with multi-level memory (user/session/agent).

**Immediate takeaways:**
- API ergonomics are clean and practical:
  - `search(query, user_id, limit)` then `add(messages, user_id)`.
- Strong “platform-first” orientation (hosted service, analytics, integrations).

**Risks:**
- Looks service-centric; open-source may still assume a specific stack.
- If it defaults to OpenAI models, we may hit the same quota/billing constraints.

**Recommendation:**
- Don’t adopt as core infra right now.
- **Mine the API design** for our own local memory store (SQLite + embeddings) and keep our implementation provider-agnostic.

Link: https://github.com/mem0ai/mem0

---

## MemoryAgentBench / LongMemEval (HUST-AI-HYZ/MemoryAgentBench)
**What it is:** A benchmark harness to evaluate “memory agents” on:
- Accurate Retrieval (AR)
- Test-Time Learning (TTL)
- Long-Range Understanding (LRU)
- Conflict Resolution (CR)

**Immediate takeaways:**
- It’s the missing piece for us: *we need an eval harness* so we don’t just vibe-code memory features.
- The harness expects keys for multiple providers and can be heavy (torch, multiple envs).

**Recommendation:**
- Use as **north-star evaluation**, but not something we run on every loop.
- Add a lightweight “mini-suite” derived from it (few tasks) that can run cheap on Gemini.

Link: https://github.com/HUST-AI-HYZ/MemoryAgentBench

---

## Proposed next step (small, reversible)
1) Add a **local-only memory layer** prototype that mirrors mem0’s API ergonomics, built on:
   - SQLite (facts table + metadata + embedding vector blob) + optional BM25 (sqlite fts5)
2) Implement a SimpleMem-style **write transform**:
   - normalize relative time → absolute ISO
   - resolve pronouns (“he/she/it”) when possible
   - store as atomic bullets
3) Later: validate via a tiny MemoryAgentBench-derived test set.

No external hosted memory services until revenue work demands it.
