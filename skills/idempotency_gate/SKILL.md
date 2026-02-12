---
name: idempotency-gate
description: Prevent irreversible or duplicated actions by forcing explicit intent + a stable idempotency key before execution.
---

# Idempotency Gate (Approval + Replay Protection)

Use this skill **before** any action that is:
- **Irreversible** (delete, revoke, rotate keys, cancel subscriptions)
- **External** (send email/SMS/WhatsApp/Telegram to a human, post publicly)
- **Expensive** (bulk API calls, paid services)
- **State-changing** in production (deploy, migrate DB, modify billing)

## What it does
1. Forces you to write a one-paragraph *Action Contract* (what/why/impact/rollback).
2. Requires a **stable idempotency key** so the same action can be retried safely.
3. (Optional) Requires a **human approval phrase** for high-risk categories.

## Action Contract (template)
Fill this out in your message *before* doing the action:

- **Action:** <verb + object>
- **Scope/Target:** <system + ids>
- **Why now:** <reason>
- **User-visible impact:** <what changes>
- **Rollback:** <how to undo / mitigation>
- **Idempotency key:** <stable key; see below>
- **Approval required?** <none | user-confirm | owner-confirm>

## Idempotency key rules
A good key is deterministic and unique to the intent:

```
<date-utc>:<system>:<action>:<target-id>:<hash-of-payload>
```

Examples:
- `2026-02-12:jiraflow:send-email:lead-183:9c1f...`
- `2026-02-12:railway:set-vars:service-abc:34aa...`

## Quick gate CLI (local helper)
The helper prints the contract and stores it under `self_improvement/idempotency/`.

```bash
python3 skills/idempotency_gate/scripts/gate.py \
  --category external \
  --action "send outreach email" \
  --target "lead:acme-cto" \
  --payload-file marketing/outreach_ready/acme_email.md
```

### Categories
- `safe` (no approval)
- `external` (approval required unless pre-approved template)
- `irreversible` (approval required)
- `prod` (approval required)

## Operational policy
- If the user has **not** explicitly asked for the action and it is `external|irreversible|prod`, **STOP and ask**.
- If you already performed the action once, only retry if the **same idempotency key** applies.

