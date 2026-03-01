# Embedding Provider Swap Spec
Date: 2026-02-28

## Problem
OpenAI embeddings are hitting quota limits (429 insufficient_quota), making memory_search unavailable. memU endpoint also returning 404 — possible Railway deployment issue.

## Proposed Fix
1. Add fallback embedding provider chain: OpenAI → Voyage AI (voyage-3-lite, free tier 50M tokens/mo) → local sentence-transformers
2. Configure via env var: `EMBED_PROVIDER_CHAIN=openai,voyage,local`
3. On 429 from primary, auto-rotate to next provider and log to `embed-failures` namespace

## Priority: P0 — memory_search is completely broken without this

## Implementation
- Railway env: add `VOYAGE_API_KEY`
- memU embed router: catch 429/quota errors, rotate provider
- Alert to Telegram if all providers exhausted
