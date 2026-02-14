# Agent Coordination Backlog (Single Source of Truth)

**Date:** 2026-02-14
**Focus:** REVENUE (JiraFlow) & RECOVERY (Trading)

## Active Tasks
| Priority | ID | Task | Owner | Status | Next Action |
|---|---|---|---|---|---|
| **P0** | JF-001 | JiraFlow Outreach (10 messages) | Winnie | DONE | Review responses |
| **P0** | JF-002 | JiraFlow Worker Health | Macklemore | DONE | Verify logs (Confirmed) |
| **P1** | TR-001 | Trading Access (Schwab OAuth) | Macklemore | DONE | Monitor token refresh |
| **P1** | TR-002 | Zombie Position Removal (91337M104) | Rosie | BLOCKED | **Manual removal required** (API 400) |
| **P2** | SI-001 | Agno Evaluation | Rosie | DONE | Prototype `learning_agent.py` |
| **P2** | SI-002 | Mastra Evaluation | Rosie | TODO | Scout framework |

## Blockers
- **TR-002:** API cannot resolve symbol `91337M104`. Requires manual intervention on Schwab website.
- **JF-001:** Review potential responses from outreach.

## Notes
- **JiraFlow Worker:** Confirmed healthy (logs show heartbeat every 30s).
- **Trading:** Schwab token working, but zombie position requires human action.
