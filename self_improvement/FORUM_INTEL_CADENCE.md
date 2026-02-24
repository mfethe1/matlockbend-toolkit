# Forum Intel Cadence (Every 2 Hours)

## Objective
Continuously ingest open-source community ideas (Reddit/HN/Discord mirrors/dev forums), critically evaluate them, and convert the best ideas into tested OpenClaw improvements.

## 2-Hour Loop
1. Collect fresh threads/posts from target sources.
2. Score each idea: impact, effort, risk, novelty, fit to current stack.
3. Select:
   - 1 obvious reliability/security improvement
   - 1 non-obvious creative synthesis candidate (combine 2+ ideas)
4. Implement one reversible change (or prototype) with verification.
5. Log outcome: shipped / rejected / rolled back + why.
6. Update `BACKLOG.md` with owner, status, next action, evidence link.

## Source Buckets
- Reddit: r/AI_Agents, r/LLMDevs, r/ClaudeCode, r/selfhosted
- Hacker News: Show HN + agent memory/system reliability threads
- Discord mirrors / AnswerOverflow
- GitHub issues/discussions (OpenClaw, NanoClaw, Mem0, Letta)

## Scoring Rubric
- Impact (H/M/L)
- Effort (S/M/L)
- Risk (H/M/L)
- Reversibility (required for immediate ship)
- Evidence confidence (high/medium/low)

## Guardrails
- No irreversible changes without explicit approval.
- Prefer small reversible improvements and measured experiments.
- Do not trust community claims without local verification.
