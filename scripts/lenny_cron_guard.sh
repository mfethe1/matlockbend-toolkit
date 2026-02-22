#!/usr/bin/env bash
set -euo pipefail

tmp=$(mktemp)
openclaw cron list --json | awk 'BEGIN{p=0} /^\{/ {p=1} p{print}' > "$tmp"

python3 - "$tmp" <<'PY'
import json,sys,time
p=sys.argv[1]
data=json.load(open(p))
now=int(time.time()*1000)
issues=[]
silent=[]
delivery_risk=[]
for j in data.get('jobs',[]):
    s=j.get('state',{})
    name=j.get('name',j.get('id'))
    cid=j.get('id')
    ce=s.get('consecutiveErrors',0) or 0
    last=s.get('lastRunAtMs')
    nxt=s.get('nextRunAtMs')
    stale = bool(last and now-last>6*60*60*1000)
    if ce>0 or stale:
        issues.append((cid,name,ce,last,nxt,s.get('lastError','')))
    if s.get('lastStatus')=='ok' and (s.get('lastDurationMs') or 0) < 50 and last:
        silent.append((cid,name,s.get('lastDurationMs')))
    d=j.get('delivery',{})
    if d.get('mode')=='announce' and not d.get('bestEffort',False):
        delivery_risk.append((cid,name,d.get('channel'),d.get('to')))
print(f"jobs={len(data.get('jobs',[]))} issues={len(issues)} silent={len(silent)} deliveryRisk={len(delivery_risk)}")
for cid,name,ce,last,nxt,err in issues[:20]:
    print(f"- {cid} | {name} | consecutiveErrors={ce} | lastRunAtMs={last} | nextRunAtMs={nxt}")
    if err:
        print(f"  lastError={err[:180]}")
for cid,name,dur in silent[:10]:
    print(f"* silent-ok? {cid} | {name} | lastDurationMs={dur}")
for cid,name,ch,to in delivery_risk[:10]:
    print(f"! delivery-risk {cid} | {name} | channel={ch} to={to}")
PY

echo "memu endpoint contract probes"
for ep in search search-text add; do
  allow=$(curl -sSI "https://api-production-86f5.up.railway.app/api/v1/memu/$ep" | awk -F': ' 'tolower($1)=="allow"{print $2}' | tr -d '\r')
  body=$(curl -sS -X POST "https://api-production-86f5.up.railway.app/api/v1/memu/$ep" -H 'content-type: application/json' -d '{"query":"health","limit":1}' || true)
  auth_state="ok"
  echo "$body" | grep -q 'Missing authentication credentials' && auth_state="auth-required"
  echo "- /api/v1/memu/$ep allow=${allow:-unknown} post=${auth_state}"
done

echo "ready=$(curl -sS https://api-production-86f5.up.railway.app/ready)"
