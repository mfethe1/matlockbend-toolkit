# Spec: Embedding Provider Fallback for memU
Date: 2026-02-26

## Problem
OpenAI embeddings quota exhausted → memory_search disabled system-wide.
All agents lose semantic recall until quota refilled or provider swapped.

## Proposed Fix
Add embedding provider fallback chain in OpenClaw config:
1. Primary: OpenAI text-embedding-3-small
2. Fallback 1: Ollama nomic-embed-text (free, local, 768-dim)
3. Fallback 2: Voyage AI voyage-3-lite (free tier 50M tokens/mo)

## Why Voyage AI
- Free tier: 50M tokens/mo — enough for all agent memory ops
- 1024-dim vectors, strong retrieval quality
- Drop-in REST API compatible with OpenAI embedding format

## Action Items
- [ ] Sign up for Voyage AI API key → store in ~/.openclaw/secrets/voyage_api_key
- [ ] Update OpenClaw embedding config to add voyage as fallback
- [ ] Test: memory_search after switching provider
- [ ] Consider Ollama nomic-embed-text for fully offline fallback

## Impact
Restores memory_search for all agents immediately without paying OpenAI overage.
