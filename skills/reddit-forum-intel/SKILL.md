---
name: reddit-forum-intel
description: Pull Reddit and forum intelligence for OpenClaw/NanoClaw/system-improvement research. Use when monitoring community discussions, extracting actionable improvements, identifying recurring pain points, or generating prioritized improvement candidates from Reddit, Hacker News, Discord mirrors, and dev forums.
---

# Reddit + Forum Intelligence

Run this workflow to produce actionable stack improvements from community chatter.

## 1) Define scope
- Focus topics: `openclaw`, `nanoclaw`, `agent memory`, `multi-agent coordination`, `cron reliability`, `security hardening`, `rate limiting`, `observability`.
- Time window: last 7–30 days unless user asks otherwise.

## 2) Gather sources
Use `web_search` for each bucket:
- Reddit (`site:reddit.com/r/...`)
- Hacker News (`site:news.ycombinator.com`)
- Discord mirrors/AnswerOverflow (`site:answeroverflow.com openclaw`)
- Dev blogs/forums (The New Stack, DEV, GitHub issues/discussions)

Use 3–5 focused queries per bucket. Keep raw links.

## 3) Extract signals
For each source, capture:
- pain point category
- proposed workaround/fix
- evidence strength (high/medium/low)
- implementation effort (S/M/L)
- expected impact (H/M/L)

## 4) Convert to backlog candidates
Create candidate items in this format:
- **Task:** <clear engineering outcome>
  - OWNER: <agent>
  - STATUS: pending
  - NEXT ACTION: <first verifiable step>
  - IMPACT: <H/M/L>
  - EFFORT: <S/M/L>
  - EVIDENCE: <url>

## 5) Prioritize
Apply order:
1. Reliability regressions causing false health or silent failure
2. Memory quality/staleness/contradiction risks
3. Security/isolation hardening
4. Throughput/cost/latency wins
5. UX/documentation improvements

## 6) Cadence
- Run weekly sweep (Monday).
- Ship at least one P0 and one P1 improvement from the sweep.
- Log what shipped and what was rejected (with reason).

## Output template
- Top 5 findings (obvious)
- Top 3 findings (non-obvious)
- Prioritized backlog deltas (P0/P1/P2)
- This week’s ship commitments by agent
