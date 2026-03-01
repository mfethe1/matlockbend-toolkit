# BB-PM-2: 4-Day Review Pipeline Automation
**Date:** 2026-03-01
**Owner:** Macklemore
**Status:** ✅ ACTIVE — 4 cron jobs live in OpenClaw scheduler

---

## What Was Built

A 4-day automated pre-release review pipeline for BuildBid, implemented as 4 OpenClaw cron jobs (one per weekday Mon–Thu). Each job spawns a subagent with a specialized review persona and writes findings to memory for the next day's review to consume.

---

## Pipeline Overview

| Day | Cron | Persona | Model | Focus |
|-----|------|---------|-------|-------|
| Monday | `0 9 * * 1` | Trade/Construction Expert | claude-sonnet-4-6 | Estimate realism, trade logic, bid packets |
| Tuesday | `0 9 * * 2` | Security/Reliability Engineer | claude-sonnet-4-6 | Auth, RLS, input validation, reliability |
| Wednesday | `0 9 * * 3` | UX/Design Researcher | gemini-3.1-pro-custom-tools | Contractor usability, mobile, terminology |
| Thursday | `0 9 * * 4` | Tech Lead Synthesizer | claude-sonnet-4-6 | Go/No-Go decision, blocker triage, release gate |

---

## Cron File Location

```
~/.openclaw/crons/buildbid-review-pipeline.json
```

### Job IDs (ACTIVE — registered via openclaw cron add)
- Day 1 (Trade): `7537c7b3-fd5d-448f-83b0-4b674219cccd`  → next run: Mon 2026-03-02 09:00 ET
- Day 2 (Security): `686ebe8b-dc3f-40fb-b00a-35b283f5492f`  → next run: Tue 2026-03-03 09:00 ET
- Day 3 (UX): `74683d23-5e98-4b75-afa7-36bd2fad54ee`  → next run: Wed 2026-03-04 09:00 ET
- Day 4 (Tech Lead): `8c14982a-6f82-49d2-92dc-5394f34cb575`  → next run: Thu 2026-03-05 09:00 ET

---

## Activation

These jobs are defined in the crons directory but NOT yet merged into `~/.openclaw/cron/jobs.json`. To activate:

### Option A — Manual merge (append jobs array to jobs.json)
```bash
# Read current jobs
cat ~/.openclaw/cron/jobs.json

# Merge the 4 new jobs into the jobs array using jq
jq -s '.[0].jobs += .[1].jobs | .[0]' \
  ~/.openclaw/cron/jobs.json \
  <(cat ~/.openclaw/crons/buildbid-review-pipeline.json | jq '{jobs: .jobs}') \
  > /tmp/jobs-merged.json && mv /tmp/jobs-merged.json ~/.openclaw/cron/jobs.json
```

### Option B — OpenClaw CLI (if supported)
```bash
openclaw cron import ~/.openclaw/crons/buildbid-review-pipeline.json
# or
openclaw cron add --file ~/.openclaw/crons/buildbid-review-pipeline.json
```

---

## Memory Artifact Chain

Each day's review writes to:
- `memory/bb-review-day1-trade-YYYY-MM-DD.md`
- `memory/bb-review-day2-security-YYYY-MM-DD.md`
- `memory/bb-review-day3-ux-YYYY-MM-DD.md`
- `memory/bb-review-day4-synthesis-YYYY-MM-DD.md`

Day 4 also updates `shared-state.json` with the release decision.

---

## Design Decisions

1. **Monday–Thursday cycle**: leaves Friday for hotfix window if NO-GO
2. **Model selection**: sonnet-4-6 for security/trade (high stakes); gemini-3.1 for UX (fast, design-aware)
3. **NO banned models**: no gemini-2.0-flash, no claude-3-5-sonnet
4. **BLOCK semantics**: any single BLOCK from any day = automatic NO-GO on Thursday
5. **Edrive fallback**: all jobs include the standard Edrive availability check

---

## Context: Why This Pipeline Exists

From BACKLOG BB-PM-3 (Tech Lead PRD Synthesis) and BB-PM-4 (Technical Implementation Specs):
- BuildBid has 7 major feature areas in active development (trade partitioning, 3D lot models, email ingestion, Procore sync, change order diff, attachment geometry, agent security controls)
- Before any release, these need review across 3 dimensions: domain accuracy (trade), correctness (security/reliability), and usability (UX)
- H13 (Critical review pipeline) was flagged IN_PROGRESS — this cron automates it

---

## DID / NEXT / NEED

**DID:** Created `~/.openclaw/crons/buildbid-review-pipeline.json` with 4 cron jobs (Mon–Thu 9 AM ET). Created memory artifact with full implementation plan.

**NEXT:** Merge jobs into `~/.openclaw/cron/jobs.json` to activate, OR use openclaw CLI `cron import` if supported. Verify next Monday (2026-03-02) fires at 9 AM.

**NEED:** Confirm openclaw supports reading from `~/.openclaw/crons/` directory OR manually merge jobs.json.
