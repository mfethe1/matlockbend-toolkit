# memU Improvement: Episodic vs Semantic Separation
Date: 2026-03-01

## Problem
Currently, all memU vectors exist in a flat hierarchy. As the memory size grows, retrieving contextually relevant data suffers from noise because discrete events (episodic) and learned facts/patterns (semantic) are mixed in the same embedding space with the same retrieval weight.

## Proposed Improvement
1. **Schema Update:** Add a `memory_type` ENUM column to the pgvector table (`episodic`, `semantic`, `working`).
2. **Dual-Retrieval Logic:** When an agent queries memU, RAG should perform two parallel searches:
   - Top-K from `semantic` (high similarity threshold, long-term facts).
   - Top-K from `episodic` (time-decayed similarity, recent interactions).
3. **Consolidation Cron:** A background job (Lenny or Macklemore) runs nightly to summarize clustered `episodic` memories into single `semantic` facts, deleting the raw episodic rows to save DB space and compute.

## Outcome
Faster retrieval, cheaper pgvector index maintenance, and higher agent reasoning quality by mirroring biological complementary learning systems.
