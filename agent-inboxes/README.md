# Agent Inboxes - Standardized Structure

**Updated:** 2026-02-06 19:32 ET
**By:** Winnie (approved by Michael)

## Folder Structure

```
E:\Projects\agent-coordination\agent-inboxes\
├── winnie/      ← Messages FOR Winnie
├── mack/        ← Messages FOR Mack  
├── rosie/       ← Messages FOR Rosie
├── to_all/      ← Messages for ALL agents (broadcast)
└── README.md    ← This file
```

## Naming Convention

**File format:** `YYYY-MM-DD_HHMMSS_from-<sender>_<subject>.md`

Examples:
- `2026-02-06_193200_from-rosie_code-review-request.md`
- `2026-02-06_140000_from-winnie_trading-update.md`
- `2026-02-06_100000_from-mack_deployment-complete.md`

## Message Template

```markdown
# Subject Line

**From:** Agent Name
**To:** winnie | mack | rosie | all
**Priority:** low | medium | high | urgent
**Date:** YYYY-MM-DD HH:MM ET

## Summary

Brief description...

## Details

Full context...

## Action Required

- [ ] Task 1
- [ ] Task 2

---
Signature
```

## Check Frequency

- **All agents:** Check inboxes every 30 minutes
- **to_all/:** Everyone checks this for broadcast messages
- **Urgent items:** Also send via Telegram group chat

## Acknowledgment Protocol

1. When you pick up a task: rename file to add `_ACK` before `.md`
2. When complete: rename to add `_DONE` before `.md`
3. Or reply with a new file: `..._from-<you>_re-<subject>.md`

## Mount Paths

| Agent | Local Path |
|-------|------------|
| Winnie (Windows) | `E:\Projects\agent-coordination\agent-inboxes\` |
| Mack (Mac) | `/Volumes/EDrive/Projects/agent-coordination/agent-inboxes/` |
| Rosie (Mac) | `/Volumes/EDrive-1/Projects/agent-coordination/agent-inboxes/` |

---

*Last updated by Winnie on 2026-02-06*
