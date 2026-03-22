# Hard Token Budget & Spend Caps
**Owner:** Sentinel (Macklemore)  
**Status:** ACTIVE — enforced at agent dispatch level  
**Last updated:** 2026-03-02

---

## Daily Spend Limits (Per Agent)

| Agent | Daily Token Budget | Daily $ Cap | Kill Action |
|-------|-------------------|-------------|-------------|
| The Plumber | 100K tokens | $5 | Stop + flag Sentinel |
| The Reader | 200K tokens | $10 | Stop + flag Sentinel |
| The Red Team | 50K tokens | $3 | HARD STOP (no exceptions) |
| Lenny self-improve | 500K tokens | $15 | Reduce frequency |
| Macklemore self-improve | 500K tokens | $15 | Reduce frequency |
| Winnie self-improve | 500K tokens | $15 | Reduce frequency |
| Rosie self-improve | 500K tokens | $15 | Reduce frequency |
| **Total daily org cap** | **~3M tokens** | **$50/day** | Alert Michael |

## Current Spend
- Today's usage: $4.74 (tracked by openrouter-cost-monitor)
- No hard limit set on OpenRouter key yet (limit=None)
- **ACTION NEEDED:** Set OpenRouter org limit to $50/day

## How to Set the Hard Cap
1. Go to https://openrouter.ai/settings/limits
2. Set daily spend limit: $50
3. Set per-key limit for The Red Team key (create separate key): $3/day
4. Add credit card alert at $40/day (10% warning)

## Dead-Man's Switch (NexusOS prerequisite)
Before The Red Team deploys, implement:
1. OpenRouter separate API key for Red Team with $3/day hard cap
2. Railway env var: RED_TEAM_TOKEN_BUDGET=50000
3. Circuit breaker: if agent makes >50 tool calls in one run, terminate
4. Nightly spend report: if yesterday > $40, pause all non-revenue crons until reviewed

## Monitoring
- `openrouter-cost-monitor.sh` runs every 6h (cron job active)
- Alerts fire if daily spend > $40
- Red Team gets its own isolated key — if it burns, it can't touch other agents' budget
