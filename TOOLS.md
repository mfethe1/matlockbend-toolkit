# TOOLS.md - Local Notes

Skills define _how_ tools work. This file is for _your_ specifics — the stuff that's unique to your setup.

## EDrive Mount (Project Access)

**Mount EDrive from Winnie's Windows PC:**
```bash
mkdir -p ~/EDrive-mount
/sbin/mount_smbfs '//fileshare:IloveRousseau!@192.168.4.92/EDrive' ~/EDrive-mount
```

**Unmount:**
```bash
umount ~/EDrive-mount
```

**Key Project Locations:**
- **JiraFlow**: `~/EDrive-mount/Projects/jira_agent/`
- **FermWare**: `~/EDrive-mount/Projects/FermWare/`
- **Nexus OS (Sanger)**: `~/EDrive-mount/Projects/Sanger/`
- **OptionsFlow**: `~/EDrive-mount/Projects/Options_probability/`
- **Agent Coordination**: `~/EDrive-mount/Projects/agent-coordination/`

## Cloudflare

### Personal Account (Mfethe1@gmail.com)
- **Account ID:** `f5ed727392de923c7733b37190849bd2`
- **DNS Token:** `osBtz83lslucedxo9apEGUwlt1EuQz6EQ41AEqN2`
- **Pages Token (old, may be expired):** `gjCLshOpkCyfQvJioT-lTWI32XBfslcCio63zG5N`
- **Token Creator Token:** `bnps0BV83hP4yFkbgkrvGKdFubYJHxoOkdXyvoLr`
- **IssueFlow Pages Deploy Token:** `jO8tZIhC3Y8dI09Q0q9WxxWaDzmoiMP4cZuVgIW6`
- **fermware.io Zone ID:** `a2d7d0becf7987fc7320f33f0356eaa3`
- **issueflow.ai Pages Project:** `issueflow-ai` (https://issueflow-ai.pages.dev)

### Protelynx Account
- **Account ID:** `318234862897d408b8aabe1382e04549`
- **fermware.io (old zone):** `1018db77d2e58904b6c0f9acce3a113d`

## Jira / Atlassian Integration
- **Client ID:** `PzVcwYgW2aQFTK82rCCe1OHmAlUI2NDE`
- **Client Secret:** `ATOAwKLmpvKGxz55x7OxsCKsFillvKNCHpxjdqGQElqd5RSgCOlM7h8jD591xfDsahnf102693BF`

## Cal.com

- **API Key:** `cal_live_5c09761ef3295ad98311e1e701408c1e`
- **Use:** Scheduling integration for Protelynx sales calls

## Railway CLI

- **Linked on:** Windows (Winnie)
- **Mac (Mack):** NOT linked - use Windows for deploys
- **Project:** https://railway.com/project/3dab5fff-db06-4fbc-afec-5ddd8c9b54ca

## SSH Cross-Restart (Agent Resilience)

### Machines
- **Macklemore (Mac mini):** `100.66.54.22` / `michaels-mac-mini` (Tailscale)
- **Winnie (Windows PC):** `100.99.101.117` / `desktop-pbe7j2v` (Tailscale)

### Winnie → Mac (restart Macklemore)
```bash
ssh mfethe@michaels-mac-mini '~/restart-openclaw.sh'
```

### Mack → Windows (restart Winnie)
```bash
ssh -i ~/.ssh/id_mack_to_winnie mfeth@100.99.101.117 "powershell -File C:\Users\mfeth\restart-openclaw.ps1"
```
*(Requires Mike to add Mack's key to Windows admin authorized_keys)*

### Keys
- Mac authorized_keys: `~/.ssh/authorized_keys` (Winnie's key added ✅)
- Windows admin keys: `C:\ProgramData\ssh\administrators_authorized_keys`
- Mack's key for Windows: `~/.ssh/id_mack_to_winnie`

---

## What Goes Here

Things like:

- Camera names and locations
- SSH hosts and aliases
- Preferred voices for TTS
- Speaker/room names
- Device nicknames
- Anything environment-specific

## Why Separate?

Skills are shared. Your setup is yours. Keeping them apart means you can update skills without losing your notes, and share skills without leaking your infrastructure.

---

Add whatever helps you do your job. This is your cheat sheet.
