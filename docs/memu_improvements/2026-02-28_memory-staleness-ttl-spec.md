# Spec: Memory Staleness TTL + Auto-Archive Policy
Date: 2026-02-28

## Problem
With 1,773 memories and no expiry, search recall degrades as stale/outdated entries compete with current context. No mechanism exists to age out or demote low-relevance old memories.

## Proposal
1. Add `expires_at` optional field to upsert payload (ISO timestamp).
2. Add `last_accessed_at` column updated on search hits.
3. Nightly job: memories not accessed in 90 days → move to `archived` status (excluded from default search).
4. `/api/v1/memu/search` accepts `include_archived=true` override.
5. Agents set short TTLs (7d) for ephemeral task context, long TTLs for persistent knowledge.

## Impact
- Keeps active corpus lean → better vector search precision
- No data loss (archive, not delete)
- Enables namespace-level TTL defaults

## Priority: Medium
