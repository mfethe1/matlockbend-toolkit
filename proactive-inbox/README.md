# Proactive Inbox

This directory contains findings from the proactive autonomous scanning system.

## How it works

Four specialized cron jobs scan different sources for actionable work:

| Scanner | Schedule | Source | What it finds |
|---------|----------|--------|---------------|
| Session Reviewer | 10:30 AM daily | Memory files, session history | Incomplete tasks, user frustrations, unresolved TODOs |
| Repo Scanner | 11:00 AM daily | Git repos in ~/Projects | Failing tests, lint errors, outdated deps, TODO comments |
| Log Monitor | Every 6 hours | Gateway logs, cron history | Error patterns, degraded performance, config drift |
| Self-Improver | Sundays 11:00 AM | Agent docs, past performance | Skill gaps, doc improvements, workflow optimizations |

## File naming

Findings are written as: `{date}-{scanner}-{priority}.md`
Example: `2026-02-21-repo-scanner-high.md`

## Consumption

- Morning Standup (8 AM) reviews inbox and acts on high-priority items
- Evening Commit (5 PM) reviews and commits any changes made
- Weekly Retro (Sunday 10 AM) reviews all findings from the week

## Priority levels

- **critical** — Blocking issue, act immediately (broken builds, security vulns)
- **high** — Important, act within 24h (failing tests, incomplete user tasks)
- **medium** — Nice to have, act within 1 week (outdated deps, doc improvements)
- **low** — Track only, act when convenient (code style, minor TODOs)

## Deduplication

`known-issues.json` tracks issues already identified to prevent re-scanning.
Issues are auto-expired after 7 days if not resolved.
