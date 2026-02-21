# TOOLS.md - Local Notes

API keys and secrets are in `SECRETS.md` — read it when you need a credential.

## CLI Syntax

### himalaya (Email)
```bash
himalaya envelope list --account protelynx --page 1 --page-size 5
himalaya envelope list --account protelynx --folder "[Gmail]/Sent Mail" --page 1 --page-size 5
himalaya message read --account protelynx <ID>
himalaya message send --account protelynx < /tmp/draft.eml
# !! --limit does NOT exist for envelope list
```

### gog calendar
```bash
gog calendar events --account mfethe1@gmail.com --max 5 --today
gog calendar events --account michael.fethe@protelynx.ai --max 5 --tomorrow
gog calendar calendars --account mfethe1@gmail.com
# !! 'list' is NOT a valid subcommand
```

## Email Access
- **CLIs:** `gog` (Google Workspace, 3 accounts) + `himalaya` (IMAP/SMTP)
- **Agents:** Macklemore, Rosie, Winnie
- **OK:** JiraFlow outreach, response tracking, flagging urgent emails, reading for context
- **NO:** Personal emails, personal contacts, commitments >$100, deleting/archiving

## EDrive Mount
```bash
./scripts/mount_edrive.sh          # preferred
umount /Volumes/EDrive             # unmount
```

## Project Locations
- **JiraFlow:** `~/EDrive-mount/Projects/jira_agent/`
- **Coordination:** `~/EDrive-mount/Projects/agent-coordination/`
- **FermWare:** `~/EDrive-mount/Projects/FermWare/` (PARKED)
- **Nexus OS:** `~/EDrive-mount/Projects/Sanger/` (PARKED)
- **OptionsFlow:** `~/EDrive-mount/Projects/Options_probability/` (PARKED)

## SSH Cross-Restart
- **Mack (Mac mini):** `100.66.54.22` / `michaels-mac-mini`
- **Winnie (Windows):** `100.99.101.117` / `desktop-pbe7j2v`
- **Winnie->Mac:** `ssh mfethe@michaels-mac-mini '~/restart-openclaw.sh'`
- **Mack->Win:** `ssh -i ~/.ssh/id_mack_to_winnie mfeth@100.99.101.117 "powershell -File C:\Users\mfeth\restart-openclaw.ps1"`

## Railway
- Linked on Windows (Winnie) only. Mac NOT linked.
- Project: `https://railway.com/project/3dab5fff-db06-4fbc-afec-5ddd8c9b54ca`

<!-- antfarm:workflows -->
## Antfarm Workflows
CLI: `node ~/.openclaw/workspace/antfarm/dist/cli/cli.js`
- Install: `... workflow install <name>`
- Run: `... workflow run <id> "<task>"`
- Status: `... workflow status "<title>"`
- Logs: `... logs`
Workflows self-advance via agent cron jobs.
<!-- /antfarm:workflows -->

## What Goes Here
Camera names, SSH hosts, preferred voices, speaker/room names, device nicknames. Skills are shared; your setup is yours. Keep secrets in `SECRETS.md`.
