#!/usr/bin/env bash
set -euo pipefail

# Daily SkillBank distillation (SkillRL-Lite)
# - distill today's logs into SkillBank
# - append a checkpoint entry to BACKLOG

ROOT="/Users/mfethe/openclaw-shared/workspace"
cd "$ROOT"

DATE_STR="${1:-$(date +%F)}"

python3 self_improvement/skillrl-lite/distill.py --date "$DATE_STR" > /tmp/skillbank_distill.out

# Append checkpoint (best-effort)
if [[ -x agent-coordination/tools/agent_checkpoint.py ]]; then
  ./agent-coordination/tools/agent_checkpoint.py \
    --agent "Macklemore" \
    --did "SkillBank distill ran for $DATE_STR" \
    --next "Agents should consult SkillBank before repeating known failures" \
    --need "none" >/dev/null || true
fi

cat /tmp/skillbank_distill.out
