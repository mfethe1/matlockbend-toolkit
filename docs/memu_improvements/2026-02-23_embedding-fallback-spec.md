# Embedding Provider Fallback Spec
**Date:** 2026-02-23 | **Confidence:** high

## Problem
`memory_search` fails entirely when OpenAI embedding quota is exhausted (429 insufficient_quota). No fallback exists — all semantic search stops.

## Proposal
1. Add a secondary embedding provider (e.g., Voyage AI, Cohere, or local `nomic-embed-text` via Ollama).
2. On primary 429/5xx, auto-switch to secondary provider for both indexing and query.
3. Store `embedding_model` metadata per entry so mixed-provider corpora can coexist.
4. Surface provider health in `/api/v1/memu/health` response.

## Acceptance Criteria
- [ ] memory_search returns results when primary provider is quota-exhausted.
- [ ] No silent embedding model mismatch (query model must match stored model).
- [ ] Health endpoint reports which embedding provider is active.
