# Disk Cleaner (Macklemore)

Use this skill when disk usage is high (>90%) or cleaning temp files is needed.

## Usage

```bash
/Users/mfethe/openclaw-shared/workspace/agents/macklemore/skills/disk-cleaner/clean.sh
```

## What it does
- Removes `~/.openclaw/logs` older than 3 days.
- Runs `npm cache verify`.
- Cleans user-owned `/tmp` files older than 2 days.
- Cleans `~/.yarn/cache` older than 7 days.
- Removes `__pycache__` directories in current workspace.
