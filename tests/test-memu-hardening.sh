#!/usr/bin/env bash
# test-memu-hardening.sh — Verifies C7 memU contract hardening
set -euo pipefail

BASE_URL="${MEMU_BASE_URL:-https://api-production-86f5.up.railway.app/api/v1/memu}"
API_KEY="${MEMU_API_KEY:-${MEMU_SHARED_SECRET:-}}"
TEST_AGENT="c7-test-agent"
TEST_PREFIX="c7test/hardening"
PASS=0; FAIL=0

if [[ -z "$API_KEY" ]]; then
  API_KEY="$(railway variables --service api --json 2>/dev/null | python3 -c 'import sys,json; d=json.load(sys.stdin); print((d.get("MEMU_API_KEY") or d.get("MEMU_SHARED_SECRET") or "").strip())' 2>/dev/null || true)"
fi
[[ -z "$API_KEY" ]] && { echo "ERROR: MEMU_API_KEY not set" >&2; exit 2; }

H=(-H "X-MemU-Key: $API_KEY" -H "Content-Type: application/json")
ok()   { PASS=$((PASS+1)); echo "  ✅ $1"; }
fail() { FAIL=$((FAIL+1)); echo "  ❌ $1"; }

echo "=== C7 memU Hardening Test ==="

# 1. Write with metadata
echo "1. Write entry with rich metadata..."
W=$(curl -s -X POST "$BASE_URL/upsert" "${H[@]}" -d '{"content":"C7 hardening alpha","metadata":{"agent":"'"$TEST_AGENT"'","key":"'"$TEST_PREFIX"'/alpha","source":"test","tags":["c7","hardening"],"custom_field":42}}')
ID1=$(echo "$W" | python3 -c 'import sys,json; print(json.load(sys.stdin).get("id",""))' 2>/dev/null)
[[ -n "$ID1" && "$ID1" != "None" ]] && ok "Wrote id=$ID1" || fail "Write failed: $W"

# 2. Verify metadata round-trip
echo "2. Verify metadata round-trip..."
S=$(curl -s -X POST "$BASE_URL/search" "${H[@]}" -d '{"query":"C7 hardening alpha","k":1,"metadata":{"agent":"'"$TEST_AGENT"'"}}')
CHECK=$(echo "$S" | python3 -c '
import sys,json; d=json.load(sys.stdin); r=d.get("results",[]); 
m=r[0]["metadata"] if r else {}
ok = m.get("agent")=="'"$TEST_AGENT"'" and m.get("custom_field")==42 and "c7" in m.get("tags",[])
print("ok" if ok else f"fail:{m}")
' 2>&1)
[[ "$CHECK" == "ok" ]] && ok "Metadata verified" || fail "Metadata: $CHECK"

# 3. Write more with common prefix
echo "3. Writing 3 more entries with prefix..."
for i in beta gamma delta; do
  R=$(curl -s -X POST "$BASE_URL/upsert" "${H[@]}" -d '{"content":"C7 prefix '"$i"'","metadata":{"agent":"'"$TEST_AGENT"'","key":"'"$TEST_PREFIX"'/'"$i"'","source":"test"}}')
  RID=$(echo "$R" | python3 -c 'import sys,json; print(json.load(sys.stdin).get("id",""))' 2>/dev/null)
  [[ -n "$RID" && "$RID" != "None" ]] && ok "Wrote $i=$RID" || fail "Write $i: $R"
done

# 4. Delete by prefix
echo "4. Delete by prefix..."
DEL=$(curl -s -X POST "$BASE_URL/delete-by-prefix" "${H[@]}" -d '{"prefix":"'"$TEST_PREFIX"'","confirm":"'"$TEST_PREFIX"'","agent_id":"'"$TEST_AGENT"'"}')
DC=$(echo "$DEL" | python3 -c 'import sys,json; d=json.load(sys.stdin); print(d.get("deleted",-1))' 2>/dev/null)
DO=$(echo "$DEL" | python3 -c 'import sys,json; print(json.load(sys.stdin).get("ok",False))' 2>/dev/null)
[[ "$DO" == "True" && "$DC" -ge 4 ]] && ok "Deleted $DC entries" || fail "Delete: $DEL"

# 5. Verify gone
echo "5. Verify entries gone..."
S2=$(curl -s -X POST "$BASE_URL/search" "${H[@]}" -d '{"query":"C7 prefix","k":10,"metadata":{"agent":"'"$TEST_AGENT"'"}}')
REM=$(echo "$S2" | python3 -c '
import sys,json; d=json.load(sys.stdin); r=d.get("results",[])
print(len([x for x in r if x.get("metadata",{}).get("key","").startswith("'"$TEST_PREFIX"'")]))
' 2>/dev/null)
[[ "$REM" == "0" ]] && ok "All deleted" || fail "Still $REM remaining"

# 6. Safety: confirm mismatch
echo "6. Safety: confirm mismatch rejected..."
BAD=$(curl -s -o /dev/null -w "%{http_code}" -X POST "$BASE_URL/delete-by-prefix" "${H[@]}" -d '{"prefix":"'"$TEST_PREFIX"'","confirm":"wrong","agent_id":"'"$TEST_AGENT"'"}')
[[ "$BAD" == "422" ]] && ok "Rejected (422)" || fail "Expected 422, got $BAD"

echo ""
echo "=== Results: $PASS passed, $FAIL failed ==="
[[ $FAIL -eq 0 ]] && echo "🎉 ALL TESTS PASSED" || echo "⚠️  Some tests failed"
exit $FAIL
