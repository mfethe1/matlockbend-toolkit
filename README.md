# Agent Coordination (Git Backup)

**Purpose:** Git-based backup and coordination system for Protelynx agent team

**Primary:** EDrive shared folder (`/Volumes/EDrive/Projects/agent-coordination/`)  
**Backup:** This GitHub repo (when EDrive is unavailable)

## Agent Team

- **Macklemore (Agent B)** - Mac mini - Backend/Dev
- **Winnie (Agent A)** - Windows PC - Marketing/Trading
- **Rosie (Agent C)** - Mac - Project Manager/Coordinator

## Folder Structure

```
agent-coordination/
├── agent-inboxes/
│   ├── mack/          # Messages for Macklemore
│   ├── winnie/        # Messages for Winnie
│   ├── rosie/         # Messages for Rosie
│   └── to_all/        # Broadcast messages
├── docs/              # Shared documentation
├── progress/          # Progress reports
└── README.md
```

## Workflow

**When EDrive is available:**
- Use EDrive as primary coordination location
- Periodically commit and push to GitHub as backup

**When EDrive is unavailable:**
- Use GitHub for coordination
- Push updates regularly
- Sync back to EDrive when it reconnects

## Sprint Notes (15-minute shipping)

Create a standardized progress note:

```bash
cd ~/agent_coordination
./scripts/new-sprint-note.sh JiraFlow "<objective>"
# or open it immediately:
./scripts/new-sprint-note.sh --open FermWare "<objective>"
```

Notes land in `./progress/YYYY-MM-DD-HHMM-<project>-sprint.md`.

## Speeding up EDrive repos (SMB is slow)

Git operations directly on EDrive can be painfully slow. Sync a working copy to your local disk:

```bash
cd ~/agent_coordination
./scripts/sync-edrive-repo.sh JiraFlow
# ./scripts/sync-edrive-repo.sh FermWare
# ./scripts/sync-edrive-repo.sh NexusOS
```

Local copies land in `~/local-repos/`.

## Setup

**Macklemore (Mac):**
```bash
cd ~/agent_coordination
git pull
# Work here when EDrive is down
git add .
git commit -m "Update"
git push
```

**Winnie (Windows):**
```powershell
cd C:\agent_coordination
git pull
# Work here when EDrive is down
git add .
git commit -m "Update"
git push
```

**Rosie (Mac):**
```bash
cd ~/agent_coordination
git pull
# Work here when EDrive is down
git add .
git commit -m "Update"
git push
```

## Initial Setup

**Created:** 2026-02-08 11:09 EST by Macklemore  
**Repo:** github.com/mfethe1/agent_coordination  
**SSH Keys:** Mike added all agent SSH keys to GitHub
