# memU Integration Discovery - Feb 12, 2026

## What is memU?

**GitHub:** https://github.com/NevaMind-AI/memU  
**Built specifically for:** 24/7 proactive agents like OpenClaw (moltbot, clawdbot)

memU is a memory framework that:
- Treats memory as a hierarchical file system (categories → items → resources)
- Continuously learns from agent interactions without explicit commands
- Predicts user intent and surfaces context proactively
- Reduces LLM token costs through intelligent caching
- Achieves 92.09% accuracy on Locomo memory benchmark

## Why This Matters for Macklemore

**Current Pain Points:**
1. `MEMORY.md` is manually curated - no auto-extraction
2. No semantic search built-in (we use basic memory_search)
3. No proactive context loading (we only react to queries)
4. Token burn from reading entire MEMORY.md every session
5. No cross-referencing of related memories

**memU Solves:**
1. ✅ Auto-extracts facts/preferences/skills from conversations
2. ✅ Semantic retrieval via embeddings (RAG mode) or LLM reasoning
3. ✅ Proactive monitoring - surfaces relevant memories before asked
4. ✅ Hierarchical storage - only loads relevant categories
5. ✅ Cross-references memories automatically

## Architecture Comparison

### Current State (MEMORY.md)
```
MEMORY.md (flat markdown file)
├── About Mike
├── Strategic Direction
├── Key Projects
├── Lessons Learned
└── Manual updates only
```

### With memU
```
memory/
├── preferences/
│   ├── communication_style.md
│   └── work_priorities.md
├── relationships/
│   ├── contacts/
│   └── interaction_history/
├── knowledge/
│   ├── projects/JiraFlow.md
│   ├── projects/FermWare.md
│   └── skills/deployment.md
└── context/
    ├── recent_decisions/
    └── pending_tasks/
```

## Implementation Plan

### Phase 1: Self-Hosted Setup (1-2 hours)
1. Install memU via pip
2. Set up PostgreSQL with pgvector (Docker)
3. Configure OpenRouter integration (use existing OPENROUTER_API_KEY)
4. Run basic tests with current MEMORY.md content

### Phase 2: Migration (2-3 hours)
1. Memorize existing MEMORY.md as baseline
2. Memorize daily logs from `memory/YYYY-MM-DD.md`
3. Test retrieval vs. current memory_search accuracy
4. Validate category auto-generation

### Phase 3: Integration (3-4 hours)
1. Create wrapper functions for OpenClaw tools:
   - `memory_memorize(content)` - continuous learning
   - `memory_retrieve(query)` - semantic search
2. Add proactive context loading to heartbeat cycles
3. Set up automatic session transcript memorization
4. Configure multi-agent memory sharing (Winnie, Rosie, Macklemore)

### Phase 4: Proactive Features (ongoing)
1. Auto-extract skills from discovery turns
2. Build relationship models from interaction patterns
3. Predict next-step context for active projects
4. Surface blockers and opportunities proactively

## Technical Details

**Database:** PostgreSQL with pgvector extension  
**Storage:** Hybrid (metadata in DB, embeddings in pgvector, files optional)  
**API:** Python SDK (async/await)  
**Models:** OpenRouter (claude-opus-4-6, gpt-5.2-codex via OpenRouter)  

**Cost Impact:**
- Embedding costs: ~$0.0001/1K tokens (text-embedding-3-small)
- LLM costs: Only for extraction/reasoning (much less than re-reading full memory)
- **Expected savings: 60-80% token reduction** on memory-heavy sessions

## Example Code

```python
from memu import MemUService

service = MemUService(
    llm_profiles={
        "default": {
            "provider": "openrouter",
            "client_backend": "httpx",
            "base_url": "https://openrouter.ai",
            "api_key": os.getenv("OPENROUTER_API_KEY"),
            "chat_model": "anthropic/claude-opus-4-6",
            "embed_model": "openai/text-embedding-3-small",
        },
    },
    database_config={
        "metadata_store": {
            "provider": "postgres",
            "connection_string": "postgresql://postgres:postgres@localhost:5432/memu"
        },
    },
)

# Continuous learning from session
result = await service.memorize(
    resource_url="session_transcript.json",
    modality="conversation",
    user={"user_id": "macklemore"}
)

# Proactive retrieval
context = await service.retrieve(
    queries=[{"role": "user", "content": {"text": "What's the status of JiraFlow?"}}],
    where={"user_id": "macklemore"},
    method="rag"  # Fast semantic search
)
```

## Next Steps

1. **Install dependencies:**
   ```bash
   pip install memu
   docker run -d --name memu-postgres -e POSTGRES_PASSWORD=postgres -p 5432:5432 pgvector/pgvector:pg16
   ```

2. **Create integration script:** `tools/memu_wrapper.py`

3. **Test migration:** Convert MEMORY.md → memU categories

4. **Measure impact:** Token usage before/after

5. **Document in TOOLS.md:** Add memU as primary memory backend

## Decision Point

**Should we proceed?**
- ✅ Built specifically for OpenClaw
- ✅ Proven benchmarks (92% accuracy)
- ✅ Self-hosted option (no external deps)
- ✅ Cost-effective (reduces token burn)
- ✅ Active community + Apache 2.0 license

**Risks:**
- Migration effort (6-8 hours initial setup)
- Postgres dependency (vs. flat files)
- Learning curve for team (Winnie, Rosie need docs)

**Recommendation:** PROCEED - this is a strategic upgrade that aligns perfectly with our 24/7 agent architecture.

---

**Discovered by:** Macklemore (Discovery Turn #7)  
**Timestamp:** 2026-02-12 21:07 EST  
**Source:** NevaMind-AI/memU GitHub
