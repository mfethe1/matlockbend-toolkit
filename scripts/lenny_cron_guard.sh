#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
python3 "$ROOT_DIR/scripts/cron_preflight.py" --manifest "$ROOT_DIR/scripts/cron_env_manifest.json" --job lenny_cron_guard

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
delivery_failures=[]
for j in data.get('jobs',[]):
    s=j.get('state',{})
    name=j.get('name',j.get('id'))
    cid=j.get('id')
    ce=s.get('consecutiveErrors',0) or 0
    last=s.get('lastRunAtMs')
    nxt=s.get('nextRunAtMs')
    # mark stale only when job is overdue beyond expected nextRun window
    overdue = bool(nxt and now > (nxt + 15*60*1000))
    stale = bool(last and now-last>6*60*60*1000 and overdue)
    last_error = (s.get('lastError','') or '')
    delivery_error = any(x in last_error.lower() for x in ["chat not found", "upgraded to a supergroup", "direct announce failed"])
    if ce>0 or stale or delivery_error:
        issues.append((cid,name,ce,last,nxt,last_error))
    if delivery_error:
        delivery_failures.append((cid,name,last_error[:180]))
    if s.get('lastStatus')=='ok' and (s.get('lastDurationMs') or 0) < 50 and last:
        silent.append((cid,name,s.get('lastDurationMs')))
    d=j.get('delivery',{})
    if d.get('mode')=='announce' and not d.get('bestEffort',False):
        delivery_risk.append((cid,name,d.get('channel'),d.get('to')))
print(f"jobs={len(data.get('jobs',[]))} issues={len(issues)} silent={len(silent)} deliveryRisk={len(delivery_risk)} deliveryFailures={len(delivery_failures)}")
for cid,name,ce,last,nxt,err in issues[:20]:
    print(f"- {cid} | {name} | consecutiveErrors={ce} | lastRunAtMs={last} | nextRunAtMs={nxt}")
    if err:
        print(f"  lastError={err[:180]}")
for cid,name,dur in silent[:10]:
    print(f"* silent-ok? {cid} | {name} | lastDurationMs={dur}")
for cid,name,ch,to in delivery_risk[:10]:
    print(f"! delivery-risk {cid} | {name} | channel={ch} to={to}")
for cid,name,err in delivery_failures[:10]:
    print(f"! delivery-failure {cid} | {name} | lastError={err}")
PY

echo "memu endpoint contract probes"
MEMU_KEY="${MEMU_API_KEY:-${MEMU_SHARED_SECRET:-}}"
if [ -z "$MEMU_KEY" ] && [ -f "$ROOT_DIR/SECRETS.md" ]; then
  MEMU_KEY=$(python3 -c 'import re,sys; text=open(sys.argv[1],encoding="utf-8",errors="ignore").read(); m=re.search(r"(?im)^\s*[-*]\s*\*\*memu[^\n:]*key[^\n:]*:\*\*\s*`([^`]+)`", text); print((m.group(1).strip() if m else ""))' "$ROOT_DIR/SECRETS.md")
fi
memu_fail=0
memu_fail_count=0
if [ -f "$ROOT_DIR/tools/memu_auth_diagnostics.py" ]; then
  diag_tmp=$(mktemp)
  if MEMU_DIAG_SKIP_ADD=0 python3 "$ROOT_DIR/tools/memu_auth_diagnostics.py" > "$diag_tmp" 2>/dev/null; then
    if python3 - "$diag_tmp" <<'PY' >/dev/null 2>&1
import json,sys
json.load(open(sys.argv[1]))
PY
    then
      python3 - "$diag_tmp" <<'PY'
import json,sys
j=json.load(open(sys.argv[1]))
for r in j.get('results',[]):
    ep = r.get('endpoint')
    if r.get('skipped'):
        print(f"- /api/v1/memu/{ep} post=skipped reason={r.get('reason')}")
        continue
    code = r.get('code')
    state = 'ok' if code == 200 else f"http-{code}"
    print(f"- /api/v1/memu/{ep} post={state} code={code} header={r.get('header')}")
compat = j.get('compatibility_probe') or {}
if compat:
    print(f"- compatibility-probe endpoint={compat.get('endpoint')} header={compat.get('header')} code={compat.get('code')} ok={compat.get('ok')} rate_limited={compat.get('rate_limited')}")
print(f"memu-auth-diagnostics-state={j.get('state', 'unknown')}")
print(f"memu-auth-diagnostics-ok={str(j.get('ok', False)).lower()}")
PY
      report_dir="$ROOT_DIR/memu-dashboard/reports"
      mkdir -p "$report_dir"
      report_ts=$(date +%Y-%m-%dT%H%M%z)
      report_file="$report_dir/auth-contract-check-${report_ts}.json"
      cp "$diag_tmp" "$report_file"
      echo "memu-auth-contract-report=$report_file"
      diag_state=$(python3 - "$diag_tmp" <<'PY'
import json,sys
try:
    d=json.load(open(sys.argv[1]))
    print(d.get('state') or ('ok' if d.get('ok') else 'error'))
except Exception:
    print('error')
PY
)
      compat_state_file="$ROOT_DIR/memory/memu-compat-alert-state.json"
      prev_compat_state="unknown"
      if [ -f "$compat_state_file" ]; then
        prev_compat_state=$(python3 - "$compat_state_file" <<'PY'
import json,sys
try:
    print((json.load(open(sys.argv[1])).get("state") or "unknown").strip())
except Exception:
    print("unknown")
PY
)
      fi

      if [ "$diag_state" = "ok" ]; then
        memu_fail=0
        memu_fail_count=0
      elif [ "$diag_state" = "rate_limited" ]; then
        memu_fail=1
        memu_fail_count=2
        echo "WARN: memu auth diagnostics returned rate_limited state" >&2
      elif [ "$diag_state" = "compatibility_drift" ]; then
        memu_fail=1
        memu_fail_count=1
        echo "WARN: memu auth compatibility drift detected (X-MemU-Key passed while X-API-Key failed)" >&2
        if [ "$prev_compat_state" != "compatibility_drift" ]; then
          if command -v openclaw >/dev/null 2>&1; then
            openclaw system event --mode now --text "[memU] compatibility_drift detected: X-MemU-Key succeeds while X-API-Key compatibility probe fails. Check auth contract drift before next release." >/dev/null 2>&1 || true
          fi
        fi
      else
        memu_fail=1
        memu_fail_count=3
      fi

      mkdir -p "$ROOT_DIR/memory"
      printf '{"ts":%s,"state":"%s"}\n' "$(date +%s)" "$diag_state" > "$compat_state_file"
    fi
  fi
  rm -f "$diag_tmp"
fi

if [ "$memu_fail_count" -eq 0 ] && [ "$memu_fail" -eq 0 ]; then
  :
else
  for ep in search search-text add; do
    allow=$(curl -sSI "https://api-production-86f5.up.railway.app/api/v1/memu/$ep" | awk -F': ' 'tolower($1)=="allow"{print $2}' | tr -d '\r')
    payload='{"query":"health","limit":1}'
    [ "$ep" = "add" ] && payload='{"content":"lenny-guard-probe","metadata":{"source":"lenny-guard"}}'

    attempt=0; state="transport-error"; body=""; http_code="000"
    while [ $attempt -lt 3 ]; do
      attempt=$((attempt+1))
      tmp_body=$(mktemp)
      if [ -n "$MEMU_KEY" ]; then
        http_code=$(curl -sS -o "$tmp_body" -w '%{http_code}' -X POST "https://api-production-86f5.up.railway.app/api/v1/memu/$ep" -H "X-API-Key: $MEMU_KEY" -H 'content-type: application/json' -d "$payload" || true)
        body=$(cat "$tmp_body")
        if echo "$body" | grep -q 'Invalid X-MemU-Key'; then
          http_code=$(curl -sS -o "$tmp_body" -w '%{http_code}' -X POST "https://api-production-86f5.up.railway.app/api/v1/memu/$ep" -H "X-MemU-Key: $MEMU_KEY" -H 'content-type: application/json' -d "$payload" || true)
          body=$(cat "$tmp_body")
        fi
      else
        http_code=$(curl -sS -o "$tmp_body" -w '%{http_code}' -X POST "https://api-production-86f5.up.railway.app/api/v1/memu/$ep" -H 'content-type: application/json' -d "$payload" || true)
        body=$(cat "$tmp_body")
      fi
      rm -f "$tmp_body"

      state="http-${http_code}"
      if [[ "$http_code" =~ ^2 ]]; then
        state="ok"
        break
      fi
      echo "$body" | grep -q 'Missing authentication credentials' && state="auth-required"
      echo "$body" | grep -q 'Invalid X-MemU-Key' && state="invalid-key-or-header-mismatch"
      [ $attempt -lt 3 ] && sleep 1
    done
    echo "- /api/v1/memu/$ep allow=${allow:-unknown} post=${state} code=${http_code} attempts=$attempt"
    if [ "$state" != "ok" ]; then
      memu_fail=1
      memu_fail_count=$((memu_fail_count+1))
    fi
  done
fi

if [ -n "$MEMU_KEY" ]; then
  memu_health=$(curl -sS -H "X-MemU-Key: $MEMU_KEY" https://api-production-86f5.up.railway.app/api/v1/memu/health)
  echo "memu-health(auth)=$memu_health"
else
  memu_health=$(curl -sS https://api-production-86f5.up.railway.app/api/v1/memu/health)
  echo "memu-health(public)=$memu_health"
fi
pairing_errs=$(tail -n 400 ~/.openclaw/logs/gateway.err.log 2>/dev/null | grep -c 'pairing required' || true)
proxy_warns=$(tail -n 400 ~/.openclaw/logs/gateway.err.log 2>/dev/null | grep -c 'Proxy headers detected from untrusted address' || true)
mem_truncs=$(tail -n 400 ~/.openclaw/logs/gateway.err.log 2>/dev/null | grep -c 'MEMORY.md is .* truncating in injected context' || true)
embed_quota_errs=$(tail -n 400 ~/.openclaw/logs/gateway.err.log 2>/dev/null | grep -c 'openai embeddings failed: 429' || true)

state_file="$ROOT_DIR/memory/guard-state.json"
prev_pairing=$pairing_errs
if [ -f "$state_file" ]; then
  prev_pairing=$(python3 - "$state_file" <<'PY'
import json,sys
try:
    print(json.load(open(sys.argv[1])).get('pairing_errs',0))
except Exception:
    print(0)
PY
)
fi
delta_pairing=$((pairing_errs - prev_pairing))
prev_mem_truncs=$mem_truncs
if [ -f "$state_file" ]; then
  prev_mem_truncs=$(python3 - "$state_file" <<'PY'
import json,sys
try:
    print(json.load(open(sys.argv[1])).get('mem_truncs',0))
except Exception:
    print(0)
PY
)
fi
delta_mem_truncs=$((mem_truncs - prev_mem_truncs))
prev_memu_fails=$memu_fail_count
if [ -f "$state_file" ]; then
  prev_memu_fails=$(python3 - "$state_file" <<'PY'
import json,sys
try:
    print(json.load(open(sys.argv[1])).get('memu_fail_count',0))
except Exception:
    print(0)
PY
)
fi
delta_memu_fails=$((memu_fail_count - prev_memu_fails))
now_epoch=$(date +%s)
prev_epoch=$now_epoch
has_prev_ts=0
if [ -f "$state_file" ]; then
  prev_epoch=$(python3 - "$state_file" <<'PY'
import json,sys,time
try:
    d=json.load(open(sys.argv[1]))
    print(d.get('ts',int(time.time())))
except Exception:
    print(int(time.time()))
PY
)
  has_prev_ts=$(python3 - "$state_file" <<'PY'
import json,sys
try:
    d=json.load(open(sys.argv[1]))
    print(1 if 'ts' in d else 0)
except Exception:
    print(0)
PY
)
fi
elapsed=$((now_epoch - prev_epoch)); [ "$elapsed" -le 0 ] && elapsed=1
[ "$has_prev_ts" -eq 0 ] && elapsed=3600
pairing_rate_per_hr=$((pairing_errs * 3600 / elapsed))
pairing_delta_rate_per_hr=$((delta_pairing * 3600 / elapsed))
prev_embed_quota_errs=$embed_quota_errs
if [ -f "$state_file" ]; then
  prev_embed_quota_errs=$(python3 - "$state_file" <<'PY'
import json,sys
try:
    print(json.load(open(sys.argv[1])).get('embed_quota_errs',0))
except Exception:
    print(0)
PY
)
fi
delta_embed_quota_errs=$((embed_quota_errs - prev_embed_quota_errs))
printf '{"ts":%s,"pairing_errs":%s,"proxy_warns":%s,"mem_truncs":%s,"memu_fail_count":%s,"embed_quota_errs":%s}\n' "$now_epoch" "$pairing_errs" "$proxy_warns" "$mem_truncs" "$memu_fail_count" "$embed_quota_errs" > "$state_file"

echo "gateway-pairing-required-last400=$pairing_errs"
echo "gateway-pairing-delta=$delta_pairing"
echo "gateway-pairing-rate-per-hour=$pairing_rate_per_hr"
echo "gateway-pairing-delta-rate-per-hour=$pairing_delta_rate_per_hr"
echo "gateway-untrusted-proxy-last400=$proxy_warns"
echo "gateway-embed-quota-errors-last400=$embed_quota_errs"
echo "gateway-embed-quota-errors-delta=$delta_embed_quota_errs"
gateway_risk_score=$(( pairing_errs + mem_truncs + (proxy_warns*2) + (memu_fail_count*10) + (embed_quota_errs*2) ))
gateway_risk_level="low"
[ "$gateway_risk_score" -ge 120 ] && gateway_risk_level="medium"
[ "$gateway_risk_score" -ge 170 ] && gateway_risk_level="high"
echo "gateway-memory-truncations-last400=$mem_truncs"
echo "gateway-memory-truncations-delta=$delta_mem_truncs"
echo "gateway-risk-score=$gateway_risk_score"
echo "gateway-risk-level=$gateway_risk_level"
memu_fail_rate=$((memu_fail_count * 100 / 3))
echo "memu-fail-count=$memu_fail_count"
echo "memu-fail-delta=$delta_memu_fails"
echo "memu-fail-rate-percent=$memu_fail_rate"
primary_incident="none"
[ "$pairing_errs" -gt 50 ] && primary_incident="gateway_pairing"
if [ "$memu_fail_count" -ge 3 ]; then primary_incident="memu_auth"; fi
echo "primary-incident=$primary_incident"
ready_tmp=$(mktemp)
for i in 1 2 3; do
  curl -sS -m 10 https://api-production-86f5.up.railway.app/ready >> "$ready_tmp" || echo '{"status":"error","checks":{"transport":"failed"}}' >> "$ready_tmp"
  echo >> "$ready_tmp"
  [ "$i" -lt 3 ] && sleep 1
done
ready_json=$(tail -n 1 "$ready_tmp")
echo "ready=$ready_json"
readiness_eval=$(python3 - "$ready_tmp" <<'PY'
import json,sys
critical={"database","redis","jira"}
states=[]
for line in open(sys.argv[1]):
    raw=line.strip()
    if not raw:
        continue
    try:
        data=json.loads(raw)
    except Exception:
        states.append("invalid-json")
        continue
    checks=data.get("checks",{}) if isinstance(data,dict) else {}
    bad=[(k,v) for k,v in checks.items() if isinstance(v,str) and v not in ("healthy","ok","unknown")]
    if not bad:
        states.append("ok")
        continue
    critical_bad=[f"{k}:{v}" for k,v in bad if k in critical]
    noncritical_bad=[f"{k}:{v}" for k,v in bad if k not in critical]
    if critical_bad:
        states.append("degraded-critical:"+",".join(sorted(critical_bad)))
    else:
        states.append("degraded-noncritical:"+",".join(sorted(noncritical_bad)))
if not states:
    print("invalid-json")
    raise SystemExit(0)
critical_hits=[s for s in states if s.startswith("degraded-critical:")]
noncritical_hits=[s for s in states if s.startswith("degraded-noncritical:")]
invalid_hits=[s for s in states if s=="invalid-json"]
ok_hits=[s for s in states if s=="ok"]
if len(critical_hits) >= 2:
    print(f"{critical_hits[-1]}|samples={','.join(states)}")
elif len(noncritical_hits) >= 2:
    print(f"{noncritical_hits[-1]}|samples={','.join(states)}")
elif len(ok_hits) >= 2:
    print(f"ok|samples={','.join(states)}")
else:
    print(f"invalid-json|samples={','.join(states)}")
PY
)
readiness_state="${readiness_eval%%|*}"
echo "readiness-state=$readiness_state"
echo "readiness-samples=${readiness_eval#*|}"
rm -f "$ready_tmp"

if [ "$pairing_errs" -gt 50 ] && [ "$delta_pairing" -gt 0 ]; then
  echo "ERROR: gateway pairing-required storm detected ($pairing_errs/400 lines, delta=$delta_pairing)" >&2
  [ "$gateway_risk_level" = "high" ] && echo "ERROR: compounded risk level high" >&2
  exit 3
fi
if [ "$pairing_errs" -gt 50 ] && [ "$delta_pairing" -lt 0 ]; then
  echo "WARN: gateway pairing high but improving ($pairing_errs/400 lines, delta=$delta_pairing)" >&2
fi
if [ "$mem_truncs" -gt 80 ] || { [ "$mem_truncs" -gt 25 ] && [ "$delta_mem_truncs" -ge 8 ]; }; then
  echo "ERROR: MEMORY.md context truncation storm detected ($mem_truncs/400 lines, delta=$delta_mem_truncs)" >&2
  exit 4
fi
if [ "$mem_truncs" -gt 25 ] && [ "$delta_mem_truncs" -ge 0 ] && [ "$delta_mem_truncs" -lt 8 ]; then
  echo "WARN: MEMORY.md truncation elevated but not spiking ($mem_truncs/400 lines, delta=$delta_mem_truncs)" >&2
fi
if [ "$mem_truncs" -gt 25 ] && [ "$delta_mem_truncs" -lt 0 ]; then
  echo "WARN: MEMORY.md truncation high but improving ($mem_truncs/400 lines, delta=$delta_mem_truncs)" >&2
fi

if [ "$embed_quota_errs" -gt 80 ] && [ "$delta_embed_quota_errs" -ge 0 ]; then
  echo "ERROR: embeddings quota failure storm detected ($embed_quota_errs/400 lines, delta=$delta_embed_quota_errs)" >&2
  exit 7
fi
if [ "$embed_quota_errs" -gt 20 ] && [ "$delta_embed_quota_errs" -gt 0 ]; then
  echo "WARN: embeddings quota failures elevated ($embed_quota_errs/400 lines, delta=$delta_embed_quota_errs)" >&2
fi

if [[ "$readiness_state" == degraded-critical:* ]]; then
  echo "ERROR: backend readiness degraded ($readiness_state)" >&2
  exit 5
fi
if [[ "$readiness_state" == degraded-noncritical:* ]]; then
  echo "WARN: backend readiness degraded ($readiness_state)" >&2
fi
if [ "$readiness_state" = "invalid-json" ]; then
  echo "ERROR: backend readiness returned invalid JSON" >&2
  exit 6
fi

if [ "$memu_fail" -ne 0 ] && [ "$delta_memu_fails" -ge 0 ]; then
  echo "ERROR: memu contract probe failed (count=$memu_fail_count, delta=$delta_memu_fails)" >&2
  exit 2
fi
if [ "$memu_fail" -ne 0 ] && [ "$delta_memu_fails" -lt 0 ]; then
  echo "WARN: memu still failing but improving (count=$memu_fail_count, delta=$delta_memu_fails)" >&2
fi

# ── Write-Read Canary ─────────────────────────────────────────────────────────
# Generate a unique token, write it via /add (authenticated), then verify it is
# retrievable via /search-text.  Failure here means the MemU write→read path is
# broken and we must surface it immediately (exit 8).
canary_token="lenny-guard-canary-$(date +%s)-$$"
echo "memu-canary-token=$canary_token"

if [ -z "$MEMU_KEY" ]; then
  echo "WARN: MEMU_KEY unset – skipping write-read canary (no auth)" >&2
else
  # Step 1: write the canary
  canary_add_body=$(printf '{"content":"%s","metadata":{"agent":"lenny","source":"lenny_cron_guard.sh","type":"canary"}}' "$canary_token")
  canary_add_code="000"; canary_add_ok=0
  for _hdr in "X-API-Key: $MEMU_KEY" "X-MemU-Key: $MEMU_KEY"; do
    canary_add_code=$(curl -sS -o /dev/null -w '%{http_code}' -X POST \
      "https://api-production-86f5.up.railway.app/api/v1/memu/add" \
      -H "$_hdr" -H 'content-type: application/json' \
      -d "$canary_add_body" || echo "000")
    if [[ "$canary_add_code" =~ ^2 ]]; then
      canary_add_ok=1
      break
    fi
  done
  echo "memu-canary-add-code=$canary_add_code memu-canary-add-ok=$canary_add_ok"

  if [ "$canary_add_ok" -eq 0 ]; then
    echo "ERROR: memu write-read canary /add failed (http $canary_add_code)" >&2
    exit 8
  fi

  # Step 2: read back via search-text – allow up to 3 attempts for indexing lag
  canary_search_body=$(printf '{"query":"%s","limit":5}' "$canary_token")
  canary_found=0
  for _attempt in 1 2 3; do
    [ "$_attempt" -gt 1 ] && sleep 2
    for _hdr in "X-API-Key: $MEMU_KEY" "X-MemU-Key: $MEMU_KEY"; do
      _resp=$(curl -sS -X POST \
        "https://api-production-86f5.up.railway.app/api/v1/memu/search-text" \
        -H "$_hdr" -H 'content-type: application/json' \
        -d "$canary_search_body" 2>/dev/null || true)
      if echo "$_resp" | grep -qF "$canary_token"; then
        canary_found=1
        break 2
      fi
    done
  done
  echo "memu-canary-found=$canary_found"

  if [ "$canary_found" -eq 0 ]; then
    echo "ERROR: memu write-read canary roundtrip FAILED – canary not found via /search-text after 3 attempts" >&2
    exit 8
  fi
  echo "memu-canary-roundtrip=ok"
fi
# ─────────────────────────────────────────────────────────────────────────────
