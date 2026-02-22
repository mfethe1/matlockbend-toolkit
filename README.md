# Agent Coordination

Central coordination repo for the Protelynx agent team.

## What this repo is for

- Team operating docs and process
- Shared status/progress logs
- Coordination artifacts and handoffs
- Backup collaboration surface when shared drives are unavailable

## Source of Truth Policy

- **Primary operational source:** EDrive shared folder (`/Volumes/EDrive-1/Projects/agent-coordination/`)
- **GitHub repo (`agent_coordination`):** durable backup + async collaboration
- If EDrive and local differ, sync intentionally (don’t blindly overwrite).

## Agent roster

- **Macklemore (Agent B):** backend / infra
- **Winnie (Agent A):** frontend / product
- **Rosie (Agent C):** research / growth
- **Lenny (Agent D):** QA / safety

## Repository layout

```text
.
├── agent-coordination/      # shared operational files / backlog / status
├── docs/                    # documentation and runbooks
├── progress/                # timestamped progress notes
├── scripts/                 # helper automation
├── memory/                  # daily memory logs
└── README.md
```

## Standard workflow

1. Pull latest changes
2. Make focused, reversible updates
3. Validate locally
4. Commit with clear message
5. Push

### Quick commands

```bash
git pull --rebase
# make changes
git add <files>
git commit -m "<clear summary>"
git push
```

## Sprint note helper

```bash
./scripts/new-sprint-note.sh JiraFlow "<objective>"
# optional:
./scripts/new-sprint-note.sh --open JiraFlow "<objective>"
```

## Working with EDrive safely

- Confirm mount exists before sync operations.
- Avoid bulk overwrite from stale local mirrors.
- Prefer small explicit sync steps with verification.

## Maintenance expectations

- Keep docs current when process changes.
- Keep backlog/status files actionable (owner + next action + blocker).
- Do not commit secrets or machine-local credentials.

---

If you’re new here: start with `AGENTS.md`, `SOUL.md`, and `HEARTBEAT.md` in this workspace.
