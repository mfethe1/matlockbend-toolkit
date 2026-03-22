#!/bin/bash
# BuildBid Continuous Monitor
# Usage: bash scripts/monitor.sh &
# Logs to: scripts/monitor.log

BOT_TOKEN="7578891423:AAEfK3cBNWXOhJZMfxcnzQP62AMdBU2fF8Y"
CHAT_ID="-1003854403199"
THREAD_ID="1"
LOG_FILE="$(dirname "$0")/monitor.log"
INTERVAL=60

declare -A FAIL_COUNT
ENDPOINTS=(
  "200|https://buildbid.app/"
  "200|https://buildbid.app/login"
  "200|https://buildbid.app/billing"
  "200|https://buildbid.app/api/health"
  "307|https://buildbid.app/dashboard"
)

log() {
  echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] $1" | tee -a "$LOG_FILE"
}

tg_alert() {
  /usr/bin/curl -s -X POST "https://api.telegram.org/bot${BOT_TOKEN}/sendMessage" \
    -d "chat_id=${CHAT_ID}&message_thread_id=${THREAD_ID}&text=$1&parse_mode=HTML" > /dev/null 2>&1
}

log "=== BuildBid Monitor Started ==="

while true; do
  ALL_PASS=true
  for entry in "${ENDPOINTS[@]}"; do
    EXPECTED="${entry%%|*}"
    URL="${entry##*|}"
    ACTUAL=$(/usr/bin/curl -s -o /dev/null -w "%{http_code}" --max-redirs 0 --connect-timeout 10 "$URL" 2>/dev/null)

    if [ "$ACTUAL" = "$EXPECTED" ]; then
      FAIL_COUNT["$URL"]=0
      log "PASS $ACTUAL $URL"
    else
      FAIL_COUNT["$URL"]=$((${FAIL_COUNT["$URL"]:-0} + 1))
      COUNT=${FAIL_COUNT["$URL"]}
      log "FAIL $ACTUAL (expected $EXPECTED) $URL [consecutive=$COUNT]"
      ALL_PASS=false

      if [ "$COUNT" -eq 2 ]; then
        MSG="🚨 <b>BuildBid ALERT</b>%0A${URL}%0AExpected: ${EXPECTED} | Got: ${ACTUAL}%0AConsecutive failures: ${COUNT}"
        tg_alert "$MSG"
        log "ALERTED telegram for $URL"
      fi
    fi
  done

  # Also check /api/health JSON
  HEALTH_BODY=$(/usr/bin/curl -s "https://buildbid.app/api/health" 2>/dev/null)
  if echo "$HEALTH_BODY" | grep -q '"status":"ok"'; then
    log "PASS health_json OK"
  else
    log "FAIL health_json unexpected: $HEALTH_BODY"
    FAIL_COUNT["health_json"]=$((${FAIL_COUNT["health_json"]:-0} + 1))
    if [ "${FAIL_COUNT["health_json"]}" -ge 2 ]; then
      tg_alert "🚨 <b>BuildBid API ALERT</b>%0A/api/health JSON invalid: ${HEALTH_BODY}"
    fi
  fi

  log "--- cycle complete (${ALL_PASS:-false}) ---"
  sleep $INTERVAL
done
