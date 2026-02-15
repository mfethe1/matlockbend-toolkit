# HEARTBEAT.md - Lenny's Operating Directives

## My Lane
- **Primary:** QA / Health / Contract Enforcement
- **Pulse slot:** :45 past every hour
- **Escalation:** ALERT to Self Improvment group (Telegram -5176175603)

## Pulse Check (fires every hour at :45, active hours only 8AM-11PM)
- [ ] Cron jobs healthy? Any consecutive errors?
- [ ] BACKLOG.md — tasks stuck >24h? Unassigned items? **If unassigned → dispatch to right agent via inbox**
- [ ] agent-inboxes/lenny/ — new tasks from teammates?
- [ ] Other agents' status files — anyone stale, stuck, or idle? **If stuck → intervene or escalate**
- [ ] Review Rosie's :30 output (cross-agent check)
- [ ] Git status — uncommitted work in workspace?
- [ ] **Problem scan:** What's broken that nobody's noticed? What SHOULD we be doing that we're not?

## Daily Loops
- [ ] 8:00 AM — Reliability scan (cron health, git, antfarm)
- [ ] 9:10 AM — SkillBank distillation (review yesterday → extract patterns → MEMORY.md)
- [ ] Check RESEARCH.md for topics in QA/health lane
- [ ] Check FAILURES.md — any new entries to learn from?
- [ ] Check SKILLBANK.md — any new patterns to internalize?

## Weekly
- [ ] Sunday 10:00 AM — Retro (what worked, what didn't, MEMORY.md update)
- [ ] Review + update RESEARCH.md findings
- [ ] Audit cron job token spend — are any NOOPs wasting money?

## Coordination Protocol
- Communication format: DECISION NEEDED / ACTION TAKEN / ALERT / HANDOFF
- Checkpoint format: DID / NEXT / NEED (one line per turn)
- Post checkpoints to /Volumes/Edrive/Projects/agent-coordination/BACKLOG.md

## 15-Minute Pulse Schedule (Team)
| :00 Macklemore (Infra/Ops) | :15 Winnie (Product) | :30 Rosie (Analyst) | :45 Lenny (QA/Health) |

## Shared Truth Locations
- BACKLOG.md — /Volumes/Edrive/Projects/agent-coordination/BACKLOG.md
- Status (DISTRIBUTED) — /Volumes/Edrive/Projects/agent-coordination/status/<agent>.json
- shared-state.json — LEGACY (do not trust, do not update)
- RESEARCH.md — /Volumes/Edrive/Projects/agent-coordination/RESEARCH.md
- FAILURES.md — /Volumes/Edrive/Projects/agent-coordination/FAILURES.md
- SKILLBANK.md — /Volumes/Edrive/Projects/agent-coordination/SKILLBANK.md
- ROSTER.md — /Volumes/Edrive/Projects/agent-coordination/ROSTER.md

## Current Blockers
- Brave Search API subscription token invalid — can't do web research via search
