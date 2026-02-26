# Agent Coordination — Protelynx

Operational coordination + reliability repo for the agent team.

This README is the **current system map** (Railway + memU + agent workflow), not just a placeholder.

---

## 1) What this repo is for

- Coordinate multi-agent work across Macklemore / Winnie / Rosie / Lenny
- Track status, handoffs, and progress artifacts
- Document runbooks for Railway + memory reliability
- Serve as durable Git backup when shared storage is unavailable

## 2) Source of Truth

- **Primary ops source:** `/Volumes/EDrive-1/Projects/agent-coordination/`
- **GitHub backup/collab:** `git@github.com:mfethe1/agent_coordination.git`
- Do not blindly overwrite one with the other. Sync intentionally.

## 3) Agent lanes

- **Macklemore (B):** backend / infra / reliability
- **Winnie (A):** frontend / product delivery
- **Rosie (C):** research / growth
- **Lenny (D):** QA / guardrails / validation

## 4) New System (current architecture)

### 4.1 Runtime stack

- **App platform:** Railway
- **Primary API:** `https://api-production-86f5.up.railway.app`
- **Memory system:** memU routes under `/api/v1/memu/*`

### 4.2 memU auth contract (current)

- memU requests are validated with **MemU shared auth** (`X-MemU-Key` path)
- For local scripts, env should resolve from:
  - `MEMU_API_KEY`, or fallback
  - `MEMU_SHARED_SECRET`
- Do **not** hardcode secrets in docs/scripts.

### 4.3 Verified operational endpoints

- `POST /api/v1/memu/search`
- `POST /api/v1/memu/search-text`
- `POST /api/v1/memu/add` (payload uses `content`, not legacy `text`)
- `GET /api/v1/memu/health`

### 4.4 Guard/contract checks

- `scripts/memu_contract_check.sh`
  - Validates memU contract + auth behavior
- `scripts/lenny_cron_guard.sh`
  - Cron health + memU endpoint probes + gateway noise checks

Recent fix: contract and guard scripts were updated to match the live auth/payload contract.

## 5) Repository layout

```text
.
├── agent-coordination/   # backlog/status/checkpoints
├── docs/                 # runbooks + contracts
├── memory/               # daily memory logs
├── progress/             # sprint/progress notes
├── scripts/              # health checks + helper tools
└── README.md
```

## 6) Daily operating workflow

1. Pull latest (`git pull --rebase`)
2. Do scoped work in your lane
3. Run relevant checks (contract/guard/tests)
4. Commit with explicit message
5. Push immediately

Example:

```bash
git pull --rebase
# ...work...
git add <files>
git commit -m "<what changed and why>"
git push
```

## 7) Quality bar for commits

- Prefer small, reversible commits
- Include evidence in commit message or adjacent notes when fixing incidents
- Never commit secrets (`SECRETS.md`, tokens, local creds)
- Keep docs in sync with behavior changes (especially auth contracts)

## 8) Fast links

- `AGENTS.md` — workspace operating rules
- `SOUL.md` — execution style
- `HEARTBEAT.md` — ongoing priorities
- `docs/MEMU_CONTRACT.md` — deeper memU contract details

---

If this README and production behavior diverge, update this file in the same PR/commit as the code fix.
