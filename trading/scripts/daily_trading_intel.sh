#!/bin/bash
# daily_trading_intel.sh — Full-stack trading intelligence sweep
# Calls: UnusualWhales, Polygon/Massive, Brave Search, memU
# Usage: ./scripts/daily_trading_intel.sh [TICKERS]
# Default tickers: SPY QQQ NVDA AAPL TSLA

set -euo pipefail

TICKERS="${1:-SPY QQQ NVDA AAPL TSLA}"
UW_KEY="86bbd090-a255-48dd-b70d-1dce74280e5a"
POLYGON_KEY="uOtZLv0MxT_iRLpgAfZznnGipU5zdinO"
MEMU_URL="https://api-production-86f5.up.railway.app/api/v1/memu"
MEMU_KEY="hEoq1voGJeKwppu89MVKwQhGDVPlN9ej7eUKCMmbke8"
TODAY=$(date +%Y-%m-%d)

echo "═══════════════════════════════════════════"
echo "  🎤 DAILY TRADING INTEL — $TODAY"
echo "═══════════════════════════════════════════"

# 1. Previous Close from Polygon
echo ""
echo "📊 PREVIOUS CLOSE"
echo "─────────────────"
for T in $TICKERS; do
  DATA=$(curl -s -m 10 "https://api.polygon.io/v2/aggs/ticker/${T}/prev?apiKey=${POLYGON_KEY}" 2>/dev/null)
  echo "$DATA" | python3 -c "
import sys, json
try:
    d = json.load(sys.stdin)
    r = d.get('results', [{}])[0]
    chg = ((r.get('c',0) - r.get('o',0)) / r.get('o',1)) * 100
    arrow = '🟢' if chg >= 0 else '🔴'
    print(f\"  {arrow} ${T}: O={r.get('o')} H={r.get('h')} L={r.get('l')} C={r.get('c')} ({chg:+.2f}%) Vol={r.get('v',0)/1e6:.1f}M\")
except: print(f'  ⚠️ ${T}: No data')
" 2>/dev/null
done

# 2. UnusualWhales Flow Alerts
echo ""
echo "🐋 UNUSUAL FLOW ALERTS (Top 15)"
echo "────────────────────────────────"
curl -s -m 15 "https://api.unusualwhales.com/api/option-trades/flow-alerts" \
  -H "Authorization: Bearer ${UW_KEY}" | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    alerts = data.get('data', [])[:15]
    for a in alerts:
        ticker = a.get('underlying_symbol', '?')
        prem = float(a.get('total_premium', a.get('premium', 0)))
        strike = a.get('strike_price', '?')
        sentiment = a.get('sentiment', a.get('put_call', '?'))
        size = '🔥' if prem > 500000 else '⚡' if prem > 200000 else '  '
        print(f'  {size} {ticker:5s} | \${prem:>12,.0f} | K={strike} | {sentiment}')
except: print('  ⚠️ Flow alerts unavailable')
" 2>/dev/null

# 3. Query memU for recent trading memories
echo ""
echo "🧠 MEMU TRADING MEMORY (Recent)"
echo "────────────────────────────────"
curl -s -m 10 "${MEMU_URL}/memories" \
  -H "X-API-Key: ${MEMU_KEY}" | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    mems = [m for m in data.get('memories', data) if m.get('namespace') == 'trading']
    mems.sort(key=lambda x: x.get('created_at', ''), reverse=True)
    for m in mems[:5]:
        print(f\"  [{m.get('key','')}] {m.get('content','')[:120]}\")
except: print('  ⚠️ memU unavailable')
" 2>/dev/null

# 4. Summary
echo ""
echo "═══════════════════════════════════════════"
echo "  📋 INTEL SWEEP COMPLETE — $TODAY"
echo "  Next: Wire into pre-trade gate + memU store"
echo "═══════════════════════════════════════════"
