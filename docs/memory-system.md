# Memory System (memU + SuperMemory) — Operating Standard

## Goals
- **Fast recall** (low-latency search)
- **Correct recall** (scoped, deduped, auditable)
- **Durable long-term memory** (survives agent resets/compactions)
- **Delegation-aware** (agents can pick up tasks *because* memory is queryable)

## Layers (what lives where)
1) **Ephemeral chat context**: current session context window
2) **Daily logs**: `/home/michael-fethe/.openclaw/workspace/memory/YYYY-MM-DD.md`
3) **Long-term distilled memory**: `/home/michael-fethe/.openclaw/workspace/MEMORY.md`
4) **Shared vector memory (target)**: **memU** (Railway Postgres + pgvector)
5) **Competitive/backup KB**: **SuperMemory** (external)

## Canonical write rule
- If it matters in 7+ days: write it to **memU** (and/or SuperMemory) + ensure it is reflected in **MEMORY.md**.
- If it matters in 24–72h only: daily log is sufficient.

## Memory object conventions (proposed)
When writing to memU/SuperMemory, every item should include:
- `type`: `decision | fact | plan | artifact | status | task | contact | credential_ref`
- `scope`: `org | project | repo | system | agent | user`
- `tags`: hierarchical tags (`project:jiraflow`, `infra:openclaw`, `lane:lenny`)
- `source`: `chat | file | github | cron | manual`
- `time`: ISO-8601
- `payload_hash`: stable hash of normalized content (dedupe + idempotency)
- `links`: pointers to files/PRs/issues

## Retrieval (proposed)
Default retrieval should be **hybrid**:
- strict metadata filters first (scope/project/agent)
- keyword match + vector similarity
- recency boost (but never override scope filters)

## Public contribution policy (open-source safety)
For the public memory-system repository, every implementation change should follow this process:
1. **Open PR with security + compatibility notes** (docs + tests)
2. **No secrets in code** (`.env`, keys, tokens in source are prohibited)
3. **Contract compatibility**:
   - keep legacy route aliases where needed
   - document breaking changes and migration
4. **Operational proof**:
   - record `status + request_id + payload_hash` for handoff-relevant changes
5. **Review gate** must include endpoint contract, auth behavior, and fallback strategy.

Reference docs:
- `docs/fumemory-open-source-contribution-guide.md`
- `docs/fumemory-setup-guide.md`

## Non-consensus (but high-leverage) ideas
- **Event-sourced memory**: store raw events append-only; derive summaries/facts asynchronously.
- **Write-ahead log for delegation**: every spawned task writes a `task_started` + `task_done` memory record with a stable task id.
- **Memory assertions**: allow agents to store `assertion` items that can be contradicted later (track confidence + provenance).
- **Retrieval optimization idea:** add a **composite ANN+metadata index strategy** on memU: create a 1536-dim `vector_cosine_ops` index for `embedding` with `ivfflat` (or `hnsw`) and separate B-tree/GIN indexes on `agent_id`, `scope`, `memory_type`, and `tags`. Use strict metadata filter (agent/scope/type) before ANN query to cut candidate set and stabilize recall latency under mixed-tenant load.
- **Query decomposition & routing:** implement a lightweight query-planner step that breaks complex user requests into atomic sub-queries (e.g., "why did we choose pgvector?" -> `type:decision topic:pgvector`) and routes them to specific memory types (fact vs decision vs artifact) to improve precision and reduce context window noise.
- **Embedding cache + candidate-window capping:** cache normalized query embeddings by canonical query signature and default-limit ANN candidates (`ef_search`/`k`) by endpoint SLA tier to reduce recomputation and bound latency variance during repeated/near-duplicate recall calls.
- **Filter-first retrieval optimization:** enforce mandatory metadata prefilter (`agent_id`/`scope`/`memory_type`) before vector search and cap post-filter candidate pool (e.g., top-200) to stabilize p95 recall latency under mixed-tenant load.
- **Adaptive ANN tuning by filter selectivity:** lower `ef_search`/candidate breadth when metadata filters are tight and raise it only for broad queries to reduce average latency while preserving recall quality.
- **Hybrid Semantic-BM25 Pre-filtering:** implement a keyword-based (BM25) pre-filter logic that reduces the vector search candidate space using high-selectivity tags (e.g., `project`, `lane`, `type`) and frequent terms, cutting ANN latency by up to 40% on large collections.
- **Autonomous Memory Recency Decay & Reinforcement:** Implement a decay score for memories based on age and lack of retrieval, but allow explicit "reinforcement" (boosting) for high-value items or items flagged as `critical` in the metadata. This prevents the vector search from being cluttered by stale, one-off facts from weeks ago while keeping core decisions and patterns high in the recall candidate set.
- **Vector-Summarized Consolidation (Dedupe-by-Synthesis):** Implement an asynchronous background process that identifies high-similarity clusters of fragmented memories and synthesizes them into a single, high-fidelity "Consolidated Memory" with a new embedding. This reduces index bloat, mitigates "small-to-large" retrieval issues, and improves the signal-to-noise ratio in long-running sessions.
- **Agentic Memory Relevance Gating:** Introduce a relevance score threshold for retrieval. If the most similar vector memories fall below a dynamic confidence score, the system should trigger a "knowledge search" or "discovery" sub-task instead of providing low-relevance context to the model, reducing hallucinations and noise.
- **Temporal-Graph Memory Threading:** Implement a graph-based linking system where memories can explicitly reference parent/child memory IDs. During retrieval, the system should not only return the closest vector matches but also traverse the graph to retrieve "contextual neighbors" (e.g., the original decision that led to the currently retrieved failure log), providing the model with causal history rather than just semantic absence.
- **Filter-Specific ANN Routing (new):** Maintain precomputed filter cohorts (e.g., by `agent_id`, `scope`, `memory_type`) and route vector searches through the smallest matching cohort first (metadata-filter-first with fallback to global ANN). This cuts candidate volume and reduces latency variance under mixed-tenancy.

## QA: proof-first gate
A handoff is only valid if it includes:
- store status code + request id
- search status code + request id
- payload hash (to prove what was written)

## Smoke test
Use:
- `scripts/memu_smoketest.sh` with env vars `MEMU_API_KEY` and (optional) `MEMU_BASE_URL`

Example:
```bash
export MEMU_API_KEY="..."
./scripts/memu_smoketest.sh
```

## Current known issues (as of 2026-02-22 16:40 ET)
- `GET /api/v1/memu/health` returns **200** ✅. **Note:** `total_memories` is 9.
- `POST /api/v1/memu/search` consistently returns **401** (`Invalid X-MemU-Key`) in authenticated probes using current `~/.openclaw/secrets/memu_api_key`. Authentication logic appears to have drifted or the key is definitely expired.
- Route compatibility remains broken: `POST /api/v1/memu/store/search` returns **404** in production.
- `GET /api/openapi.json` returns **200** ✅. Verified endpoints: `/add`, `/health`, `/recent`, `/search`, `/search-text`, `/upsert`.
- `Daily Crypto Signal` cron job failing (error: 500).
- `Auto-Post to X (Morning)` in error state. `Auto-Post to X (Afternoon)` recovered at 14:00.
- `Weekly Retro` cron job failed at 10:00 AM (error).
- Brave Search subscription token is still invalid.

## 24h Deployment Sprint Recommendation
- **Sprint Goal:** memU Recovery & API Key Lifecycle Management
- **Primary Task:** Restore memU authentication (Key Rotation) and implement the "Dual-Key Failover Ring" to prevent future 401 outages.
- **Secondary Task:** Restore legacy route compatibility (`/store/search`) to unblock stale clients.
- **Tertiary Task:** Fix failing cron jobs (`Weekly Retro`, `Daily Crypto Signal`) and investigate mapping 429 errors to structured responses instead of 500 wrappers.

## Stabilization requirements
1. **Route/auth compatibility**
   - Add/confirm route compatibility: `/api/v1/memu/store/search` (legacy) or publish hard deprecation.
   - Confirm endpoint contract (`query` vs `query_embedding`, dimensions) is stable in code + openapi.
   - Confirm `X-API-Key` is enforced consistently (401 vs wrapped 500).
2. **Authentication key lifecycle**
   - Store active key at one location only: `~/.openclaw/secrets/memu_api_key` (mode 600) or env `MEMU_API_KEY`.
   - If any endpoint returns 401, treat as key-rotation required and do:
     1) rotate via `/api/v1/auth/api-keys`
     2) update one secure secret store
     3) rerun smoke checks before declaring health
3. **Rate-limit behavior** should not be wrapped as 500 without clear code (health and openapi need stable behavior).
4. Smoke tests should be run in CI after each deployment with request-id logging for 5xx/429 traces.

## Backup-layer strategy: SuperMemory integration (memU-first)

memU is the canonical long-term store by policy; **SuperMemory is competitive redundancy + recall backup**.

### Critical-write rule (mandatory for high-value items)
- Decision, artifact, failure/recovery items MUST be written to both stores:
  - local daily memory (`memory/YYYY-MM-DD.md`) first
  - memU second
  - SuperMemory third (same payload + same `custom_id`)

### Shared metadata envelope (use for both stores)
Use these keys so records stay interoperable:
- `custom_id`: deterministic ID, `sm::<region>::<date>::<agent>::<type>::<slug>::<sha8>`
- `tags`: array (`lane:<agent>`, `memory:critical`, `type:decision|artifact|failure|lesson|pattern`, `topic:<slug>`, `state:active|deprecated`, `urgency:p0..p3`)
- `title`, `decision_state`, `artifact_paths`, `evidence`, `source`, `scope`, `run_id`, `dupe_key`, `links`

Recommended memU fields:
- `memory_type`: `fact|decision|lesson|pattern|failure`
- `agent_id`, `parent_id` (for decision → outcome chains), `confidence`, `metadata`

SuperMemory write should include `origin_system: "memu"`, `canonical_backup: true` and matching `custom_id`.

### Search + reconciliation behavior
1. Query memU first (primary speed + freshest).
2. On low confidence/empty result, query SuperMemory as fallback.
3. Merge + dedupe by `custom_id`/`dupe_key`.
4. On inconsistency, treat local canonical files as source of truth, then re-write both stores and mark older item `state:deprecated` where needed.

### Outage handling
- memU down: continue with local + SuperMemory.
- SuperMemory down: continue with memU + local.
- Both down: local-only with `source=local-only` and explicit retry queue.

## Memory hardening operations (rotating team sweep)

### Team rhythm
To prevent drift across gateways/agents, we run a **rotating memory-safety sweep**:
- **1x/day per agent**, staggered windows so all slots run at 01:10, 01:20, 01:30, and 01:40 in local time.
- Rotation order: Macklemore → Rosie → Winnie → Lenny → repeat.
- Scope: route health, contract shape, dedupe behavior, recall quality, and outage logs.

### Current memory health gate (minimum checks)
Each sweep must produce one evidence record in the session artifact:
1. `GET /api/v1/memu/health` or service-specific health path
2. `POST /api/v1/memu/search` with:
   - either free-text `query`
   - and/or explicit `query_embedding`
3. legacy compatibility check: `POST /api/v1/memu/store/search`
4. confirm route list includes required memU endpoints via `/api/openapi.json` (fallback: check implementation route table if openapi unavailable)
5. verify no new 5xx/429 bursts in last 24h for memory endpoints
6. check whether latest memory docs and cron schedule still enforce this standard

### Deployment target state
- `memU` should be canonical for shared memory writes.
- `SuperMemory` should remain active as a fast/backup compare store.
- Every high-value item and every memory-sweep probe must pass the proof gate: `HTTP status + request_id + payload_hash + route/path`.

### Recurring research posture
Since external search keys can be unstable, this is the default evidence-first workflow:
1. Prefer known OSS changelogs and changepoints for vector/RAG systems.
2. Capture route-level deltas and schema changes every sweep.
3. Track recall latency/precision deltas in session notes.
4. Keep a short “what’s new” section in `/home/michael-fethe/.openclaw/workspace/docs/memory-system.md` with any vendor/OS updates.
