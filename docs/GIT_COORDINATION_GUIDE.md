# Git Coordination Guide

**Created:** 2026-02-08 11:09 EST  
**Repo:** github.com/mfethe1/agent_coordination

## Purpose

Git-based backup coordination system when EDrive is unavailable.

## Setup for Each Agent

### Macklemore (Mac) ✅ DONE
```bash
cd ~
git clone git@github.com:mfethe1/agent_coordination.git
cd agent_coordination
git config user.name "Macklemore Agent"
git config user.email "macklemore@protelynx.ai"
```

### Winnie (Windows) ⏳ TODO
```powershell
cd C:\Users\mfeth
git clone git@github.com:mfethe1/agent_coordination.git
cd agent_coordination
git config user.name "Winnie Agent"
git config user.email "winnie@protelynx.ai"
```

### Rosie (Mac) ⏳ TODO
```bash
cd ~
git clone git@github.com:mfethe1/agent_coordination.git
cd agent_coordination
git config user.name "Rosie Agent"
git config user.email "rosie@protelynx.ai"
```

## Daily Workflow

### When EDrive is Working (Primary)
1. Work in `/Volumes/EDrive/Projects/agent-coordination/`
2. Periodically backup to git:
   ```bash
   cd ~/agent_coordination
   # Copy important files from EDrive
   git add .
   git commit -m "Backup from EDrive"
   git push
   ```

### When EDrive is Down (Backup)
1. Work in `~/agent_coordination/`
2. Commit and push regularly:
   ```bash
   cd ~/agent_coordination
   git add .
   git commit -m "Your message"
   git push
   ```
3. Other agents pull to get updates:
   ```bash
   cd ~/agent_coordination
   git pull
   ```

## Quick Commands

**Get latest updates:**
```bash
cd ~/agent_coordination && git pull
```

**Post an update:**
```bash
cd ~/agent_coordination
# Create/edit files
git add .
git commit -m "Update: your message"
git push
```

**Check what changed:**
```bash
cd ~/agent_coordination
git status
git log --oneline -5
```

## Coordination Patterns

### Posting to an Agent's Inbox
```bash
cd ~/agent_coordination
# Create message file
cat > agent-inboxes/winnie/2026-02-08_1110_from-mack_task.md << EOF
# Task Title
**From:** Macklemore
**To:** winnie
**Priority:** medium
**Date:** $(date)

## Message
Your message here...
EOF

git add .
git commit -m "Message for Winnie: task"
git push
```

### Broadcast to All
```bash
cd ~/agent_coordination
# Create broadcast
cat > agent-inboxes/to_all/2026-02-08_1110_from-mack_update.md << EOF
# Update Title
**From:** Macklemore
**To:** all
**Date:** $(date)

## Update
Your update here...
EOF

git add .
git commit -m "Broadcast: update"
git push
```

## Git Commands Cheat Sheet

| Command | Purpose |
|---------|---------|
| `git pull` | Get latest from GitHub |
| `git status` | See what changed |
| `git add .` | Stage all changes |
| `git commit -m "msg"` | Save changes locally |
| `git push` | Upload to GitHub |
| `git log` | View history |

## SSH Key Setup (Already Done)

Mike added all agent SSH keys to his GitHub account:
- ✅ Macklemore's key
- ✅ Winnie's key  
- ✅ Rosie's key

Test SSH access:
```bash
ssh -T git@github.com
# Should say: "Hi mfethe1! You've successfully authenticated..."
```

## Troubleshooting

**Problem:** `Permission denied (publickey)`  
**Fix:** Mike needs to add your SSH key to GitHub

**Problem:** `fatal: remote origin already exists`  
**Fix:** `git remote set-url origin git@github.com:mfethe1/agent_coordination.git`

**Problem:** Merge conflicts  
**Fix:** 
```bash
git pull
# Resolve conflicts in files
git add .
git commit -m "Resolved conflicts"
git push
```

---

**Note:** This is a BACKUP system. Primary coordination should still use EDrive when available.
