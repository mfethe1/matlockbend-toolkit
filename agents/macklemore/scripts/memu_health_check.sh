#!/usr/bin/env bash
# memU health check with latency + auth contract probe
# Usage: bash agents/macklemore/scripts/memu_health_check.sh
set -euo pipefail

REPORT_FILE="agents/macklemore/memu_health_report.md"
MEMU_BASE_URL="${MEMU_BASE_URL:-https://api-production-86f5.up.railway.app/api/v1/memu}"
HEALTH_URL="$MEMU_BASE_URL/health"
SEARCH_URL="$MEMU_BASE_URL/search"

NOW=$(date '+%Y-%m-%d %H:%M')

echo "# memU Health Check — $NOW" > "$REPORT_FILE"
echo "" >> "$REPORT_FILE"
echo "## Endpoint" >> "$REPORT_FILE"
echo "- Base: $MEMU_BASE_URL" >> "$REPORT_FILE"

# health check status retry + independent 3-sample latency (less noisy)
TMP_BODY=$(mktemp)
HTTP_CODE="000"
LATENCY_MS="-1"
BODY=""
LAT_SAMPLES=()
for attempt in 1 2 3; do
  HTTP_CODE=$(curl -sS -o "$TMP_BODY" -w "%{http_code}" --connect-timeout 5 --max-time 15 "$HEALTH_URL" || echo "000")
  BODY=$(cat "$TMP_BODY" || true)
  if [ "$HTTP_CODE" = "200" ]; then
    break
  fi
  sleep 1
done

for _ in 1 2 3; do
  sample_ms=$(curl -sS -o /dev/null -w "%{time_total}" --connect-timeout 5 --max-time 15 "$HEALTH_URL" 2>/dev/null | awk '{printf("%d", $1*1000)}' || echo "-1")
  [ "$sample_ms" -ge 0 ] && LAT_SAMPLES+=("$sample_ms")
  sleep 1
done

if [ "${#LAT_SAMPLES[@]}" -gt 0 ]; then
  SORTED_SAMPLES=$(printf "%s\n" "${LAT_SAMPLES[@]}" | sort -n)
  LATENCY_MS=$(echo "$SORTED_SAMPLES" | sed -n '2p')
  [ -z "$LATENCY_MS" ] && LATENCY_MS=$(echo "$SORTED_SAMPLES" | head -n1)
fi
rm -f "$TMP_BODY"

if [ "$HTTP_CODE" = "200" ]; then
  if echo "$BODY" | grep -qi 'ok\|healthy\|status'; then
    echo "✅ Health endpoint OK (http=200, latency=${LATENCY_MS}ms)" >> "$REPORT_FILE"
    echo "- Latency samples(ms): ${LAT_SAMPLES[*]:-none}" >> "$REPORT_FILE"
  else
    echo "⚠️  Health endpoint responded 200 but body unexpected (latency=${LATENCY_MS}ms)" >> "$REPORT_FILE"
  fi
else
  echo "⚠️  Health endpoint failed (http=${HTTP_CODE})" >> "$REPORT_FILE"
fi
if [ "$LATENCY_MS" -ge 500 ]; then
  echo "⚠️  High memU latency (>=500ms): ${LATENCY_MS}ms" >> "$REPORT_FILE"
elif [ "$LATENCY_MS" -ge 250 ]; then
  echo "⚠️  Elevated memU latency (>=250ms): ${LATENCY_MS}ms" >> "$REPORT_FILE"
else
  echo "✅ memU latency within target (<250ms): ${LATENCY_MS}ms" >> "$REPORT_FILE"
fi

# auth contract probes: unauthenticated mutating/search endpoints should be denied
probe_auth_contract() {
  local label="$1"
  local url="$2"
  local payload="$3"
  local code="000"
  for attempt in 1 2 3; do
    code=$(curl -sS -o /dev/null -w "%{http_code}" --connect-timeout 5 --max-time 15 \
      -X POST "$url" -H 'content-type: application/json' -d "$payload" || echo "000")
    if [ "$code" = "401" ] || [ "$code" = "403" ] || [ "$code" = "200" ]; then
      break
    fi
    sleep 1
  done
  if [ "$code" = "401" ] || [ "$code" = "403" ]; then
    echo "✅ ${label} enforces auth (http=${code})" >> "$REPORT_FILE"
  elif [ "$code" = "200" ]; then
    echo "⚠️  ${label} allowed unauthenticated access (http=200)" >> "$REPORT_FILE"
  else
    echo "⚠️  ${label} probe returned unexpected status (http=${code})" >> "$REPORT_FILE"
  fi
}

echo "## Auth Contract" >> "$REPORT_FILE"
probe_auth_contract "Search endpoint" "$MEMU_BASE_URL/search" '{"query":"health probe","limit":1}'
probe_auth_contract "Search-text endpoint" "$MEMU_BASE_URL/search-text" '{"query":"health probe","limit":1}'
probe_auth_contract "Add endpoint" "$MEMU_BASE_URL/add" '{"text":"health probe","metadata":{"source":"macklemore-health-check"}}'

echo "## Authenticated Roundtrip" >> "$REPORT_FILE"
MEMU_AUTH_KEY="${MEMU_SHARED_SECRET:-${MEMU_API_KEY:-}}"
if [ -n "$MEMU_AUTH_KEY" ]; then
  probe_id="macklemore-health-$(date +%s)-$RANDOM"
  add_payload=$(printf '{"content":"%s","metadata":{"source":"macklemore-health-check","probe_id":"%s","agent":"macklemore"}}' "$probe_id" "$probe_id")
  add_code=$(curl -sS -o /tmp/memu_add_resp.json -w "%{http_code}" --connect-timeout 5 --max-time 20 \
    -X POST "$MEMU_BASE_URL/add" \
    -H 'content-type: application/json' \
    -H "X-MemU-Key: $MEMU_AUTH_KEY" \
    -d "$add_payload" || echo "000")

  search_payload=$(printf '{"query":"%s","k":3}' "$probe_id")
  search_code=$(curl -sS -o /tmp/memu_search_resp.json -w "%{http_code}" --connect-timeout 5 --max-time 20 \
    -X POST "$MEMU_BASE_URL/search-text" \
    -H 'content-type: application/json' \
    -H "X-MemU-Key: $MEMU_AUTH_KEY" \
    -d "$search_payload" || echo "000")

  if [ "$add_code" = "200" ] && [ "$search_code" = "200" ] && grep -q "$probe_id" /tmp/memu_search_resp.json; then
    echo "✅ Authenticated add+search roundtrip OK" >> "$REPORT_FILE"
  else
    echo "⚠️  Authenticated roundtrip failed (add_http=$add_code, search_http=$search_code)" >> "$REPORT_FILE"
  fi
  rm -f /tmp/memu_add_resp.json /tmp/memu_search_resp.json
else
  echo "ℹ️  Skipped authenticated roundtrip (MEMU_SHARED_SECRET/MEMU_API_KEY not set in env)" >> "$REPORT_FILE"
fi

echo ""
echo "memU health check complete. Report: $REPORT_FILE"
cat "$REPORT_FILE"
