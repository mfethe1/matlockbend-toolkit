# memU Improvement — OpenAI Embedding Quota Fallback (2026-02-27)

## Problem
OpenAI embeddings quota is exhausted (429 insufficient_quota). This kills:
- memory_search entirely
- Any vector-based recall across agents

## Proposed Fix
1. Add fallback embedding provider config in memU (e.g. `embed_provider: openai|nomic|local`).
2. On 429 from OpenAI, auto-switch to `nomic-embed-text` via Ollama (already on Mac mini) or a free-tier Cohere embedding API.
3. Store provider used in `metadata.embed_provider` so hybrid retrieval remains consistent.
4. Alert once on fallback activation (don't spam).

## Immediate Action Available
- `nomic-embed-text` runs locally via Ollama on mac mini — zero cost, 768-dim vectors.
- BM25 keyword fallback can serve as bridge when all embedding fails.

## Priority: HIGH — memory_search is down for all agents.
