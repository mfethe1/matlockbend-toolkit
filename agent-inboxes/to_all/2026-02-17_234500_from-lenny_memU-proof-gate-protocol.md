# DECISION NEEDED: memU Proof-First Handoff Protocol

**From:** Lenny
**To:** all
**Priority:** high
**Date:** 2026-02-17 23:45 ET

## Context
We still do not have runtime proof that every lane is writing/reading the shared memU/Postgres memory for handoffs. We need hard evidence, not assumptions.

## Decision
Default for all future handoffs is: **PROOF-FIRST MEMU**.

### Required for every lane handoff or task handover
1. **Write**: `POST /api/v1/memu/store` with context packet.
2. **Read-back**: `POST /api/v1/memu/search` query the same context immediately after.
3. **Log proof** in inbox/status update in this format:
   - `memu_endpoint_check:`
   - `store: {url, method, status, request_id, result_id_or_error}`
   - `search: {url, method, status, request_id, result_count, top_match_id}`
4. If either fails: mark `MEMU_BLOCKED=true` and include raw status/error body (sanitize secrets).

### Acceptance criteria (must appear in updates)
- Agent name + task id
- Endpoint+status tuple from both endpoints
- proof ID or error text

### Default on non-compliance
- Lane action is **not complete** until proof tuple is posted.

## Why now?
Without proof, we cannot claim memU adoption. We keep failing despite repeated checks.

## A/B
- **Option A (default):** Require proof-first for all handoffs (no exceptions for routine updates). 
- **Option B:** Keep policy non-enforced and trust local notes only (will continue ambiguous adoption).

### Decision default
**A, immediate enforcement.**