#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${MEMU_BASE_URL:-https://api-production-86f5.up.railway.app/api/v1/memu}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SECRETS_FILE="${SECRETS_FILE:-$ROOT/SECRETS.md}"

if [[ -z "${MEMU_API_KEY:-}" ]] && [[ -f "$SECRETS_FILE" ]]; then
if [ -z "$API_KEY" ] && [ -f "$HOME/.openclaw/secrets/memu_api_key" ]; then API_KEY=$(cat "$HOME/.openclaw/secrets/memu_api_key"); fi  MEMU_API_KEY="$(awk -F'`' '/memU API Key/{print $2; exit}' "$SECRETS_FILE")"
fi

if [[ -z "${MEMU_API_KEY:-}" ]]; then
if [ -z "$API_KEY" ] && [ -f "$HOME/.openclaw/secrets/memu_api_key" ]; then API_KEY=$(cat "$HOME/.openclaw/secrets/memu_api_key"); fi  echo "MEMU_CANARY_FAIL missing_api_key"
  exit 2
fi

nonce="canary-$(date -u +%Y%m%dT%H%M%SZ)-$RANDOM"
payload_add=$(printf '{"content":"%s","metadata":{"source":"memu_write_read_canary","nonce":"%s"}}' "$nonce" "$nonce")
payload_search='{"query":"canary","limit":1}'
payload_search_text=$(printf '{"query":"%s","limit":3}' "$nonce")

post_json() {
  local endpoint="$1"
  local data="$2"
  local header_name="$3"
  curl -sS -m 20 -w "\n%{http_code}" -X POST "$BASE_URL/$endpoint" \
    -H 'content-type: application/json' \
    -H "$header_name: $MEMU_API_KEY" \
    --data "$data"
}

split_response() {
  local raw="$1"
  body="${raw%$'\n'*}"
  code="${raw##*$'\n'}"
}

# Primary contract
raw=$(post_json "search" "$payload_search" "X-MemU-Key"); split_response "$raw"; s_code="$code"
raw=$(post_json "search-text" "$payload_search_text" "X-MemU-Key"); split_response "$raw"; st_code="$code"
raw=$(post_json "add" "$payload_add" "X-MemU-Key"); split_response "$raw"; a_code="$code"

# Read-after-write retry (indexing can be near-real-time, not instant)
found=0
st_body=""
for wait_s in 0 1 2 3; do
  [[ "$wait_s" -gt 0 ]] && sleep "$wait_s"
  raw=$(post_json "search-text" "$payload_search_text" "X-MemU-Key"); split_response "$raw"; st_code="$code"; st_body="$body"
  if grep -q "$nonce" <<<"$st_body"; then
    found=1
    break
  fi
done

# Compatibility probe
raw=$(post_json "search-text" "$payload_search_text" "X-API-Key"); split_response "$raw"; compat_code="$code"

if [[ "$s_code" != "200" || "$st_code" != "200" || "$a_code" != "200" ]]; then
  echo "MEMU_CANARY_FAIL primary_auth search=$s_code search_text=$st_code add=$a_code compat=$compat_code"
  exit 1
fi

if [[ "$found" != "1" ]]; then
  echo "MEMU_CANARY_FAIL roundtrip_missing nonce=$nonce search_text_code=$st_code"
  exit 1
fi

echo "MEMU_CANARY_OK search=$s_code search_text=$st_code add=$a_code compat_search_text=$compat_code nonce=$nonce"