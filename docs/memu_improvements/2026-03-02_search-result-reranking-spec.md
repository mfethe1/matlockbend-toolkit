# memU Search Result Reranking Spec
**Date:** 2026-03-02

## Problem
Vector cosine similarity alone surfaces semantically-close but contextually-stale results. Recent research (RAPTOR, MemoryOS) shows hybrid reranking improves retrieval relevance by 20-35%.

## Proposal: Lightweight Reranker on Search Path
After vector retrieval, apply a scoring function that blends:
- `semantic_score`: cosine similarity (existing)
- `recency_score`: exp decay on `created_at` (half-life = 7 days)
- `access_score`: log(1 + access_count) normalized

Final score = 0.6*semantic + 0.25*recency + 0.15*access

## Implementation
1. Add `rerank=true` query param to `GET /memories/search`.
2. Compute composite score in-process after vector fetch.
3. Return `_rerank_score` in response metadata for transparency.

## Expected Gain
- Fresher, high-access memories rise above stale near-duplicates.
- No schema changes; pure read-path scoring.

## Owner
Macklemore (infra)
