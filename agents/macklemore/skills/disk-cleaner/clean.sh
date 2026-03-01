#!/bin/bash
# Safer disk cleanup script
set -e

echo "Disk Usage Before: $(df -h / | tail -1 | awk '{print $5}')"

# 1. Clear old OpenClaw logs (>3 days)
find ~/.openclaw/logs -name "*.log" -mtime +3 -type f -delete
find ~/.openclaw/logs -name "*.log.*" -mtime +3 -type f -delete

# 2. Clear old npm cache (>7 days)
npm cache verify >/dev/null 2>&1

# 3. Clear old /tmp files (>2 days)
# specific to user to avoid permission errors
find /tmp -user $(whoami) -mtime +2 -type f -delete 2>/dev/null || true

# 4. Clear old yarn cache if exists
if [ -d ~/.yarn/cache ]; then
  find ~/.yarn/cache -mtime +7 -type f -delete
fi

# 5. Clear old python cache
find . -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true

# 6. Docker Prune (Aggressive)
if command -v docker &> /dev/null; then
    docker system prune -a -f --volumes
fi

echo "Disk Usage After: $(df -h / | tail -1 | awk '{print $5}')"
