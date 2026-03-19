#!/usr/bin/env bash
# memU health check with latency + auth contract probe
# Usage: bash agents/macklemore/scripts/memu_health_check.sh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"
REPORT_FILE="$WORKSPACE_ROOT/agents/macklemore/memu_health_report.md"
MEMU_BASE_URL="${MEMU_BASE_URL:-https://api-production-86f5.up.railway.app/api/v1/memu}"
HEALTH_URL="$MEMU_BASE_URL/health"
LOCAL_FUMEMORY_URL="${LOCAL_FUMEMORY_URL:-http://127.0.0.1:8000}"
LOCAL_FUMEMORY_HEALTH_URL="$LOCAL_FUMEMORY_URL/health"
LOCAL_FUMEMORY_ROOT="$WORKSPACE_ROOT/fumemory"
LOCAL_FUMEMORY_LOG="/tmp/fumemory_local_uvicorn.log"
LOCAL_FUMEMORY_PID_FILE="/tmp/fumemory_local_uvicorn.pid"

# Optional local secret bootstrap for unattended cron runs.
# Loads MEMU_SHARED_SECRET / MEMU_API_KEY if present, without printing values.
if [ -z "${MEMU_SHARED_SECRET:-}" ] && [ -z "${MEMU_API_KEY:-}" ]; then
  for f in "$WORKSPACE_ROOT/.env" "$WORKSPACE_ROOT/secrets/memu.env" "$HOME/.config/memu.env"; do
    if [ -f "$f" ]; then
      # shellcheck disable=SC1090
      set -a; . "$f"; set +a
      if [ -n "${MEMU_SHARED_SECRET:-}" ] || [ -n "${MEMU_API_KEY:-}" ]; then
        break
      fi
    fi
  done
fi

# Extract memU key from local SECRETS.md (markdown) and prefer it over stale exported env keys.
# Expected token format: memu_xxx
if [ -f "$WORKSPACE_ROOT/SECRETS.md" ]; then
  md_key=$(grep -Eo 'memu_[A-Za-z0-9_]+' "$WORKSPACE_ROOT/SECRETS.md" | head -n1 || true)
  if [ -n "$md_key" ]; then
    export MEMU_API_KEY="$md_key"
  fi
fi

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

STATE_FILE="$WORKSPACE_ROOT/agents/macklemore/memu_health_state.env"
NOW=$(date '+%Y-%m-%d %H:%M')

echo "# memU Health Check — $NOW" > "$REPORT_FILE"
echo "" >> "$REPORT_FILE"
echo "## Endpoint" >> "$REPORT_FILE"
echo "- Base: $MEMU_BASE_URL" >> "$REPORT_FILE"
echo "- Local fumemory: $LOCAL_FUMEMORY_URL" >> "$REPORT_FILE"

post_json_code() {
  local url="$1"
  local payload="$2"
  local out="$3"
  local auth_key="${4:-}"
  local auth_mode="${5:-x-memu-key}"

  local headers_file="$TMP_DIR/headers_${RANDOM}.txt"
  local http_code="000"

  for attempt in 1 2 3; do
    if [ -n "$auth_key" ]; then
      if [ "$auth_mode" = "bearer" ]; then
        http_code=$(curl -sS -D "$headers_file" -o "$out" -w "%{http_code}" --connect-timeout 5 --max-time 20 \
          -X POST "$url" \
          -H 'content-type: application/json' \
          -H "Authorization: Bearer $auth_key" \
          -d "$payload" || echo "000")
      elif [ "$auth_mode" = "x-api-key" ]; then
        http_code=$(curl -sS -D "$headers_file" -o "$out" -w "%{http_code}" --connect-timeout 5 --max-time 20 \
          -X POST "$url" \
          -H 'content-type: application/json' \
          -H "X-API-Key: $auth_key" \
          -d "$payload" || echo "000")
      else
        http_code=$(curl -sS -D "$headers_file" -o "$out" -w "%{http_code}" --connect-timeout 5 --max-time 20 \
          -X POST "$url" \
          -H 'content-type: application/json' \
          -H "X-MemU-Key: $auth_key" \
          -d "$payload" || echo "000")
      fi
    else
      http_code=$(curl -sS -D "$headers_file" -o "$out" -w "%{http_code}" --connect-timeout 5 --max-time 20 \
        -X POST "$url" \
        -H 'content-type: application/json' \
        -d "$payload" || echo "000")
    fi

    if [ "$http_code" != "429" ]; then
      break
    fi

    retry_after=$(awk 'BEGIN{IGNORECASE=1} /^retry-after:/ {gsub("\r", "", $2); print $2; exit}' "$headers_file")
    if [ -z "${retry_after:-}" ] || ! [[ "$retry_after" =~ ^[0-9]+$ ]]; then
      retry_after=$attempt
    fi
    [ "$retry_after" -gt 5 ] && retry_after=5
    sleep "$retry_after"
  done

  echo "$http_code"
}

is_rate_limited_response() {
  local code="$1"
  local body="$2"
  [ "$code" = "429" ] || { [ "$code" = "500" ] && echo "$body" | grep -qi 'rate limit exceeded'; }
}

MEMU_AUTH_KEY="${MEMU_API_KEY:-${MEMU_SHARED_SECRET:-}}"

sample_health_latency_ms() {
  local ms="-1"
  if [ -n "$MEMU_AUTH_KEY" ]; then
    ms=$(curl -sS -o /dev/null -w "%{time_total}" --connect-timeout 5 --max-time 15 -H "X-MemU-Key: $MEMU_AUTH_KEY" "$HEALTH_URL" 2>/dev/null | awk '{printf("%d", $1*1000)}' || echo "-1")
  else
    ms=$(curl -sS -o /dev/null -w "%{time_total}" --connect-timeout 5 --max-time 15 "$HEALTH_URL" 2>/dev/null | awk '{printf("%d", $1*1000)}' || echo "-1")
  fi
  echo "$ms"
}

local_fumemory_http_code() {
  curl -sS -o /dev/null -w "%{http_code}" --connect-timeout 2 --max-time 5 "$LOCAL_FUMEMORY_HEALTH_URL" 2>/dev/null || echo "000"
}

ensure_local_fumemory_running() {
  local code
  code=$(local_fumemory_http_code)
  if [ "$code" = "200" ]; then
    return 0
  fi

  if [ ! -d "$LOCAL_FUMEMORY_ROOT" ] || [ ! -x "$LOCAL_FUMEMORY_ROOT/venv/bin/python" ] || [ ! -f "$LOCAL_FUMEMORY_ROOT/memu/api.py" ]; then
    return 1
  fi

  if ! pgrep -f "uvicorn memu.api:app --host 127.0.0.1 --port 8000" >/dev/null 2>&1; then
    (
      cd "$LOCAL_FUMEMORY_ROOT"
      set -a
      [ -f .env ] && . ./.env
      set +a
      nohup venv/bin/python -m uvicorn memu.api:app --host 127.0.0.1 --port 8000 >>"$LOCAL_FUMEMORY_LOG" 2>&1 &
      echo $! > "$LOCAL_FUMEMORY_PID_FILE"
    )
  fi

  for _ in 1 2 3 4 5 6 7 8 9 10; do
    code=$(local_fumemory_http_code)
    if [ "$code" = "200" ]; then
      return 0
    fi
    sleep 1
  done

  return 1
}

compute_latency_stats() {
  if [ "$#" -eq 0 ]; then
    echo "-1 -1"
    return
  fi
  printf "%s\n" "$@" | sort -n | awk '
    {a[NR]=$1}
    END {
      if (NR==0) { print "-1 -1"; exit }
      mid=int(NR/2)+1
      p95=int((NR*95 + 99)/100)
      if (p95 < 1) p95=1
      if (p95 > NR) p95=NR
      print a[mid], a[p95]
    }'
}

# health check status retry + independent auth-aware latency sampling (less noisy)
health_body="$TMP_DIR/health_body.json"
HTTP_CODE="000"
LATENCY_MS="-1"
P95_LATENCY_MS="-1"
BODY=""
LAT_SAMPLES=()
LAT_SAMPLES_PREWARM=()
WARMUP_APPLIED=0
for attempt in 1 2 3; do
  if [ -n "$MEMU_AUTH_KEY" ]; then
    HTTP_CODE=$(curl -sS -o "$health_body" -w "%{http_code}" --connect-timeout 5 --max-time 15 -H "X-MemU-Key: $MEMU_AUTH_KEY" "$HEALTH_URL" || echo "000")
  else
    HTTP_CODE=$(curl -sS -o "$health_body" -w "%{http_code}" --connect-timeout 5 --max-time 15 "$HEALTH_URL" || echo "000")
  fi
  BODY=$(cat "$health_body" || true)
  if [ "$HTTP_CODE" = "200" ]; then
    break
  fi
  sleep "$attempt"
done

for _ in 1 2 3 4 5; do
  sample_ms=$(sample_health_latency_ms)
  [ "$sample_ms" -ge 0 ] && LAT_SAMPLES+=("$sample_ms")
  sleep 0.5
done

LAT_SAMPLES_PREWARM=("${LAT_SAMPLES[@]}")
if [ "${#LAT_SAMPLES_PREWARM[@]}" -gt 0 ]; then
  prewarm_stats=$(compute_latency_stats "${LAT_SAMPLES_PREWARM[@]}")
  prewarm_median=$(echo "$prewarm_stats" | awk '{print $1}')
  prewarm_p95=$(echo "$prewarm_stats" | awk '{print $2}')
  # If we see a cold-start style spike, warm and re-sample to avoid noisy false paging.
  if [ "$prewarm_p95" -ge 500 ] || [ "$prewarm_median" -ge 350 ]; then
    WARMUP_APPLIED=1
    for _ in 1 2 3; do
      sample_health_latency_ms >/dev/null || true
      sleep 0.2
    done
    LAT_SAMPLES=()
    for _ in 1 2 3 4 5; do
      sample_ms=$(sample_health_latency_ms)
      [ "$sample_ms" -ge 0 ] && LAT_SAMPLES+=("$sample_ms")
      sleep 0.5
    done
  fi
fi

if [ "${#LAT_SAMPLES[@]}" -gt 0 ]; then
  stats=$(compute_latency_stats "${LAT_SAMPLES[@]}")
  LATENCY_MS="$(echo "$stats" | awk '{print $1}')"
  P95_LATENCY_MS="$(echo "$stats" | awk '{print $2}')"
fi

BREACH_250_COUNT=0
for s in "${LAT_SAMPLES[@]:-}"; do
  if [ -n "$s" ] && [ "$s" -ge 250 ]; then
    BREACH_250_COUNT=$((BREACH_250_COUNT + 1))
  fi
done

if [ "$HTTP_CODE" = "200" ]; then
  if echo "$BODY" | grep -qi 'ok\|healthy\|status'; then
    echo "✅ Health endpoint OK (http=200, latency=${LATENCY_MS}ms)" >> "$REPORT_FILE"
    echo "- Latency samples(ms): ${LAT_SAMPLES[*]:-none}" >> "$REPORT_FILE"
    echo "- p95 latency(ms): ${P95_LATENCY_MS}" >> "$REPORT_FILE"
    if [ "$WARMUP_APPLIED" = "1" ]; then
      echo "- Warmup applied: yes (prewarm samples(ms): ${LAT_SAMPLES_PREWARM[*]:-none})" >> "$REPORT_FILE"
    fi
  else
    echo "⚠️  Health endpoint responded 200 but body unexpected (latency=${LATENCY_MS}ms)" >> "$REPORT_FILE"
  fi
else
  echo "⚠️  Health endpoint failed (http=${HTTP_CODE})" >> "$REPORT_FILE"
fi

# latency trend state (persist streaks to avoid one-off false alarms)
LAST_MEDIAN_MS="-1"
LAST_P95_MS="-1"
ELEVATED_STREAK="0"
HIGH_STREAK="0"
if [ -f "$STATE_FILE" ]; then
  # shellcheck disable=SC1090
  . "$STATE_FILE" || true
fi

if [ "$LATENCY_MS" -ge 500 ] || [ "$P95_LATENCY_MS" -ge 500 ]; then
  HIGH_STREAK=$((HIGH_STREAK + 1))
  ELEVATED_STREAK=$((ELEVATED_STREAK + 1))
  if [ "$HIGH_STREAK" -ge 2 ]; then
    echo "⚠️  High memU latency sustained ${HIGH_STREAK} runs (median=${LATENCY_MS}ms, p95=${P95_LATENCY_MS}ms)" >> "$REPORT_FILE"
  else
    echo "⚠️  High memU latency spike (median=${LATENCY_MS}ms, p95=${P95_LATENCY_MS}ms)" >> "$REPORT_FILE"
  fi
elif [ "$LATENCY_MS" -ge 250 ] || { [ "$P95_LATENCY_MS" -ge 250 ] && [ "$BREACH_250_COUNT" -ge 3 ]; }; then
  HIGH_STREAK="0"
  ELEVATED_STREAK=$((ELEVATED_STREAK + 1))
  if [ "$ELEVATED_STREAK" -ge 3 ]; then
    echo "⚠️  Elevated memU latency sustained ${ELEVATED_STREAK} runs (median=${LATENCY_MS}ms, p95=${P95_LATENCY_MS}ms, samples>=250ms=${BREACH_250_COUNT}/5)" >> "$REPORT_FILE"
  else
    echo "⚠️  Elevated memU latency transient (run ${ELEVATED_STREAK}; median=${LATENCY_MS}ms, p95=${P95_LATENCY_MS}ms, samples>=250ms=${BREACH_250_COUNT}/5)" >> "$REPORT_FILE"
  fi
elif [ "$P95_LATENCY_MS" -ge 250 ]; then
  HIGH_STREAK="0"
  ELEVATED_STREAK="0"
  echo "ℹ️  Isolated tail-latency spike (median=${LATENCY_MS}ms, p95=${P95_LATENCY_MS}ms, samples>=250ms=${BREACH_250_COUNT}/5); not paging" >> "$REPORT_FILE"
else
  HIGH_STREAK="0"
  ELEVATED_STREAK="0"
  echo "✅ memU latency within target (<250ms median+p95): median=${LATENCY_MS}ms, p95=${P95_LATENCY_MS}ms" >> "$REPORT_FILE"
fi

cat > "$STATE_FILE" <<EOF
LAST_MEDIAN_MS=$LATENCY_MS
LAST_P95_MS=$P95_LATENCY_MS
ELEVATED_STREAK=$ELEVATED_STREAK
HIGH_STREAK=$HIGH_STREAK
LAST_RUN_AT="$NOW"
EOF

echo "## Local fumemory" >> "$REPORT_FILE"
local_code=$(local_fumemory_http_code)
if [ "$local_code" = "200" ]; then
  echo "✅ Local fumemory healthy (http=200)" >> "$REPORT_FILE"
elif ensure_local_fumemory_running; then
  echo "✅ Local fumemory recovered via auto-start (http=200)" >> "$REPORT_FILE"
  if [ -f "$LOCAL_FUMEMORY_PID_FILE" ]; then
    echo "- PID: $(cat "$LOCAL_FUMEMORY_PID_FILE" 2>/dev/null || echo unknown)" >> "$REPORT_FILE"
  fi
  echo "- Log: $LOCAL_FUMEMORY_LOG" >> "$REPORT_FILE"
else
  echo "⚠️  Local fumemory unavailable (http=${local_code})" >> "$REPORT_FILE"
  if [ -f "$LOCAL_FUMEMORY_LOG" ]; then
    echo '- Startup log tail:' >> "$REPORT_FILE"
    echo '```' >> "$REPORT_FILE"
    tail -n 12 "$LOCAL_FUMEMORY_LOG" >> "$REPORT_FILE"
    echo '```' >> "$REPORT_FILE"
  fi
fi

# auth contract probes: unauthenticated mutating/search endpoints should be denied
MEMU_GLOBAL_RATE_LIMITED=0

probe_auth_contract() {
  local label="$1"
  local url="$2"
  local payload="$3"

  if [ "$MEMU_GLOBAL_RATE_LIMITED" = "1" ]; then
    echo "⚠️  ${label} skipped: global memU rate limit active; auth contract deferred" >> "$REPORT_FILE"
    return
  fi
  local code="000"
  local tmp="$TMP_DIR/auth_probe_${RANDOM}.json"
  local body=""
  local invalid_code="000"
  local invalid_body=""
  local invalid_tmp="$TMP_DIR/auth_probe_invalid_${RANDOM}.json"

  for attempt in 1 2 3; do
    code=$(post_json_code "$url" "$payload" "$tmp")
    body=$(cat "$tmp" 2>/dev/null || true)

    # Accept explicit auth/rate-limit responses quickly
    if [ "$code" = "401" ] || [ "$code" = "403" ] || [ "$code" = "200" ] || [ "$code" = "429" ]; then
      break
    fi

    # Railway/JiraFlow wrapper can convert HTTPException(429/401/403) into http=500
    if [ "$code" = "500" ] && echo "$body" | grep -qi 'rate limit exceeded'; then
      break
    fi
    if [ "$code" = "500" ] && echo "$body" | grep -qi 'invalid x-memu-key\|invalid memu api key'; then
      break
    fi

    sleep "$attempt"
  done

  # If unauthenticated probe is rate-limited, run an explicit invalid-key probe to still verify auth contract.
  if [ "$code" = "429" ] || { [ "$code" = "500" ] && echo "$body" | grep -qi 'rate limit exceeded'; }; then
    invalid_code=$(post_json_code "$url" "$payload" "$invalid_tmp" "invalid-health-probe-key" "x-memu-key")
    invalid_body=$(cat "$invalid_tmp" 2>/dev/null || true)

    # Some deployments expect X-API-Key or Authorization bearer instead of X-MemU-Key.
    if ! { [ "$invalid_code" = "401" ] || [ "$invalid_code" = "403" ] || { [ "$invalid_code" = "500" ] && echo "$invalid_body" | grep -qi 'invalid x-memu-key\|invalid memu api key\|invalid token\|unauthorized'; }; }; then
      invalid_code=$(post_json_code "$url" "$payload" "$invalid_tmp" "invalid-health-probe-key" "x-api-key")
      invalid_body=$(cat "$invalid_tmp" 2>/dev/null || true)
    fi
    if ! { [ "$invalid_code" = "401" ] || [ "$invalid_code" = "403" ] || { [ "$invalid_code" = "500" ] && echo "$invalid_body" | grep -qi 'invalid x-memu-key\|invalid memu api key\|invalid token\|unauthorized'; }; }; then
      invalid_code=$(post_json_code "$url" "$payload" "$invalid_tmp" "invalid-health-probe-key" "bearer")
      invalid_body=$(cat "$invalid_tmp" 2>/dev/null || true)
    fi
  fi

  if [ "$code" = "401" ] || [ "$code" = "403" ]; then
    echo "✅ ${label} enforces auth (http=${code})" >> "$REPORT_FILE"
  elif [ "$code" = "200" ]; then
    echo "⚠️  ${label} allowed unauthenticated access (http=200)" >> "$REPORT_FILE"
  elif [ "$code" = "429" ] && { [ "$invalid_code" = "401" ] || [ "$invalid_code" = "403" ] || { [ "$invalid_code" = "500" ] && echo "$invalid_body" | grep -qi 'invalid x-memu-key\|invalid memu api key\|invalid token\|unauthorized'; }; }; then
    echo "✅ ${label} enforces auth (rate-limited unauth probe; invalid-key probe denied http=${invalid_code})" >> "$REPORT_FILE"
  elif [ "$code" = "429" ] && [ "$invalid_code" = "429" ]; then
    MEMU_GLOBAL_RATE_LIMITED=1
    echo "⚠️  ${label} blocked by global rate limit (unauth+invalid probes both 429); auth contract deferred" >> "$REPORT_FILE"
  elif [ "$code" = "429" ]; then
    echo "⚠️  ${label} probe rate-limited (http=429); auth contract inconclusive" >> "$REPORT_FILE"
  elif [ "$code" = "500" ] && echo "$body" | grep -qi 'rate limit exceeded' && { [ "$invalid_code" = "401" ] || [ "$invalid_code" = "403" ] || { [ "$invalid_code" = "500" ] && echo "$invalid_body" | grep -qi 'invalid x-memu-key\|invalid memu api key\|invalid token\|unauthorized'; }; }; then
    echo "✅ ${label} enforces auth (wrapped 500/429 on unauth probe; invalid-key probe denied http=${invalid_code})" >> "$REPORT_FILE"
  elif [ "$code" = "500" ] && echo "$body" | grep -qi 'rate limit exceeded' && [ "$invalid_code" = "429" ]; then
    MEMU_GLOBAL_RATE_LIMITED=1
    echo "⚠️  ${label} blocked by global rate limit (wrapped 500/429 + invalid probe 429); auth contract deferred" >> "$REPORT_FILE"
  elif [ "$code" = "500" ] && echo "$body" | grep -qi 'rate limit exceeded'; then
    echo "⚠️  ${label} probe hit upstream rate limit (wrapped http=500/429); auth contract inconclusive" >> "$REPORT_FILE"
  elif [ "$code" = "500" ] && echo "$body" | grep -qi 'invalid x-memu-key\|invalid memu api key'; then
    echo "✅ ${label} enforces auth (wrapped http=500 with Invalid X-MemU-Key)" >> "$REPORT_FILE"
  else
    echo "⚠️  ${label} probe returned unexpected status (http=${code})" >> "$REPORT_FILE"
  fi
}

echo "## Auth Contract" >> "$REPORT_FILE"
probe_auth_contract "Search endpoint" "$MEMU_BASE_URL/search" '{"query":"health probe","k":1}'
probe_auth_contract "Search-text endpoint" "$MEMU_BASE_URL/search-text" '{"query":"health probe","k":1}'
probe_auth_contract "Add endpoint" "$MEMU_BASE_URL/add" '{"content":"health probe","metadata":{"source":"macklemore-health-check"}}'

echo "## Authenticated Roundtrip" >> "$REPORT_FILE"
if [ -n "$MEMU_AUTH_KEY" ]; then
  probe_id="memu-probe-$(date +%s)-$RANDOM"
  probe_content="Memory retrieval validation token $probe_id"
  add_payload=$(printf '{"content":"%s","metadata":{"source":"macklemore-health-check","probe_id":"%s","agent":"macklemore"}}' "$probe_content" "$probe_id")

  add_resp="$TMP_DIR/memu_add_resp.json"
  search_resp="$TMP_DIR/memu_search_resp.json"
  add_body=""
  search_body=""

  auth_modes=("x-memu-key" "x-api-key" "bearer")
  auth_mode_used=""
  roundtrip_rate_limited=0

  for mode in "${auth_modes[@]}"; do
    auth_mode_used="$mode"
    add_code=$(post_json_code "$MEMU_BASE_URL/add" "$add_payload" "$add_resp" "$MEMU_AUTH_KEY" "$auth_mode_used")
    add_body=$(cat "$add_resp" 2>/dev/null || true)

    search_payload=$(printf '{"query":"%s","k":3}' "$probe_id")
    search_code=$(post_json_code "$MEMU_BASE_URL/search" "$search_payload" "$search_resp" "$MEMU_AUTH_KEY" "$auth_mode_used")
    search_body=$(cat "$search_resp" 2>/dev/null || true)

    if { [ "$add_code" = "200" ] || [ "$add_code" = "201" ]; } && [ "$search_code" = "200" ]; then
      break
    fi

    if is_rate_limited_response "$add_code" "$add_body" || is_rate_limited_response "$search_code" "$search_body"; then
      roundtrip_rate_limited=1
      sleep 2
    fi
  done

  if { [ "$add_code" = "200" ] || [ "$add_code" = "201" ]; } && [ "$search_code" = "200" ] && grep -q "$probe_id" "$search_resp"; then
    echo "✅ Authenticated add+search roundtrip OK (auth_mode=$auth_mode_used)" >> "$REPORT_FILE"
  elif [ "$roundtrip_rate_limited" = "1" ]; then
    echo "⚠️  Authenticated roundtrip deferred by upstream rate limiting (add_http=$add_code, search_http=$search_code)" >> "$REPORT_FILE"
  else
    echo "⚠️  Authenticated roundtrip failed (add_http=$add_code, search_http=$search_code, auth_modes_tried=${auth_modes[*]})" >> "$REPORT_FILE"
  fi
else
  echo "ℹ️  Skipped authenticated roundtrip (MEMU_SHARED_SECRET/MEMU_API_KEY not set in env)" >> "$REPORT_FILE"
fi

echo ""
echo "memU health check complete. Report: $REPORT_FILE"
cat "$REPORT_FILE"
