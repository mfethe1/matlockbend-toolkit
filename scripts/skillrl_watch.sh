#!/usr/bin/env bash
set -euo pipefail

# Daily watcher for aiming-lab/SkillRL
# - scans GitHub Atom feeds via blogwatcher
# - prints unread items (title + url)
# - marks them read (so we only alert once)

blogwatcher scan >/dev/null

UNREAD=$(blogwatcher articles || true)

if echo "$UNREAD" | grep -qi "no unread\|Unread articles (0)"; then
  echo "SkillRL watch: no updates."
  exit 0
fi

echo "SkillRL watch: updates detected"
# Print a compact list of unread items
python3 - <<'PY'
import re, subprocess
out = subprocess.check_output(['blogwatcher','articles'], text=True)
items=[]
cur={}
for line in out.splitlines():
    m=re.match(r"\s*\[(\d+)\] \[new\] (.+)$", line)
    if m:
        if cur: items.append(cur)
        cur={'id':m.group(1),'title':m.group(2).strip()}
        continue
    if 'URL:' in line:
        cur['url']=line.split('URL:',1)[1].strip()
if cur: items.append(cur)
for it in items[:15]:
    print(f"- {it.get('title')}\n  {it.get('url')}")
PY

# mark all as read to avoid repeat alerts
blogwatcher read-all -y >/dev/null
