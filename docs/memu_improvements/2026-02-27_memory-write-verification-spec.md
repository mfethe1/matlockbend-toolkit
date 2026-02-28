# Memory Write Verification Spec
Date: 2026-02-27

## Problem
Agents write to memU but have no lightweight way to confirm the write succeeded and is retrievable. Silent write failures go undetected.

## Proposal: Write-Then-Read Verification
After every `POST /api/memories`, immediately issue a `GET /api/memories/{id}` or narrow search to confirm round-trip. If not found within 2s, retry once then log to `FAILURES.md`.

## Implementation
- Wrap memU writes in a `memu_write_verified(namespace, content)` helper.
- On success: return memory id.
- On failure: append to local `memu_write_failures.log` and alert via Telegram if >3 in 1h.

## Priority: Medium
