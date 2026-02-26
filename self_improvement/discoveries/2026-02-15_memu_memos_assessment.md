# memU + MemOS (MemTensor) — Legitimacy + Integration Fit (2026-02-15)

## TL;DR
- **MemOS (MemTensor/MemOS)**: appears *legit as a project/company* (papers + docs + PyPI package + hosted “MemOS Cloud”), but **strongly oriented around their hosted API + plugin** ecosystem. Likely useful as a *reference architecture / eval target*, not something we should adopt as a core dependency right now.
- **memU (NevaMind-AI/memU)**: open-source Python “proactive memory framework” with a PyPI package and examples, but README is **marketing-heavy** and positions itself as an **OpenClaw alternative bot** (memu.bot). It may be more “product” than “library”, and it requires **Python 3.13+** per README badge. Worth a quick local smoke test later, but not a near-term integration candidate.

## What I verified (from public sources)

### MemOS (https://github.com/MemTensor/MemOS)
- Repo is active-looking and explicitly labeled **Preview**.
- Has **documentation site** (memos-docs.openmem.net) with sections for cloud + open source + MCP integration.
- README references:
  - **PyPI package**: `MemoryOS`
  - **ArXiv papers**: 2507.03724 and 2505.22101
  - A separate repo for **MemOS-Cloud-OpenClaw-Plugin** (cloud plugin).
- Net: plausible that the “OpenClaw plugin” is primarily a **cloud-backed memory API** (meaning external dependency, key management, vendor risk).

### memU (https://github.com/NevaMind-AI/memU)
- README includes:
  - PyPI badge (`memu-py`)
  - Apache 2.0
  - “examples/proactive” walkthrough
  - Strong emphasis on “**OpenClaw alternative**” product (memu.bot)
- Concept: memory as **filesystem-like hierarchy** (categories/items/crossrefs).

## Integration fit for *our* setup (OpenClaw)

### What we actually need right now
1. **Cheap, local persistence** (SQLite is fine) with deterministic read/write + retrieval.
2. **A simple contract**: `recall(context) → {snippets}` then `save(new_facts/preferences)`.
3. Minimal external dependencies (avoid vendor lock / hosted APIs) until revenue engine is stable.

### MemOS — Pros/Cons
**Pros**
- Has benchmarks + papers + a coherent “memory OS” narrative.
- Has MCP/agent framework docs (could map to OpenClaw skills/tools).

**Cons / Risks**
- Strong push toward **cloud** + API keys.
- “Plugin” path likely means **shipping user data to third-party service** (not acceptable by default).
- As “Preview”, could be churny.

**Recommendation**
- Treat MemOS as **reference + eval target**.
- If we ever test, do so only in **local/open-source mode** and behind an explicit “data egress allowed” switch.

### memU — Pros/Cons
**Pros**
- Open-source + PyPI suggests it’s runnable.
- “Filesystem memory” model is compatible with our current folder-based memory approach.

**Cons / Risks**
- Requirements hint at **Python 3.13+** (our stack is mostly Node/Python mixed; adding a strict 3.13 floor is friction).
- README reads like a **bot product** rather than a focused embeddable library.

**Recommendation**
- Not an integration target right now.
- If curious, do a later **smoke test**: run their proactive example and see whether it’s mainly prompts + embeddings or anything novel.

## Next best step (if we do anything)
- Continue with the **Agno SQLite persistence** harness (already in repo) and/or **SimpleMem** evaluation.
- Add an internal “memory interface” abstraction first, then swap backends.

