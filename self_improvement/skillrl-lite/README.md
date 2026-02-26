# SkillRL-Lite (for OpenClaw)

SkillRL (arXiv:2602.08234) proposes:
- Distill raw trajectories into reusable skills (success patterns + failure lessons)
- Store skills in a hierarchical SkillBank (general + task-specific)
- Recursively evolve skills based on validation failures

The upstream repo currently says **"Getting Started (Coming Soon)"** (code not released yet), so this folder implements a pragmatic, file-based adaptation that matches our agent network.

## What we implement

### 1) Experience-based distillation (daily)
Input sources:
- `agent-coordination/BACKLOG.md` checkpoints
- `memory/YYYY-MM-DD.md`
- optional: trading logs / outreach logs

Outputs:
- `skillbank/general/*.md`
- `skillbank/tasks/<domain>/*.md`
- `skillbank/failures/*.md`

### 2) Hierarchical SkillBank
- **General skills**: reusable operator patterns (lane-lock, escalation, "do it not talk", etc.)
- **Task skills**: JiraFlow outreach, trading reliability, Railway deploy, etc.
- **Failure lessons**: short “do / don’t / why” snippets

### 3) Recursive evolution loop (weekly)
- Pick 1-2 "validation failures" (missed deadline, broken job, confusion in chat)
- Generate/modify skills
- Add a quick regression checklist

## How to run

```bash
python3 self_improvement/skillrl-lite/distill.py --date 2026-02-13
```

It will append/update skills based on the day’s logs.

## Notes
- This is *not* RL training; it’s the **SkillBank + evolution loop** adapted for our ops.
- Once memU(Postgres+pgvector) is live, we can store SkillBank in the DB too, but files remain the source of truth.
