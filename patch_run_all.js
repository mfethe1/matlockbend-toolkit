const fs = require('fs');
let content = fs.readFileSync('/Users/mfethe/openclaw-shared/workspace/agents/macklemore/scripts/run_all.sh', 'utf8');

// Replace the naive grep -i "error" with something smarter for Gateway logs.
const oldLogCheck = `ERRORS=$(tail -n 20 ~/.openclaw/logs/gateway.err.log 2>/dev/null | grep -i "error" || true)
if [ -z "$ERRORS" ]; then
  echo -e "\${GREEN}No recent errors found in last 20 lines.\${NC}"
else
  echo -e "\${RED}Found errors:\${NC}"
  echo "$ERRORS" | head -n 3
  echo "..."
fi`;

const newLogCheck = `PAIRING_FAILS=$(tail -n 50 ~/.openclaw/logs/gateway.err.log 2>/dev/null | grep -c "reason=pairing required" || true)
REAL_ERRORS=$(tail -n 50 ~/.openclaw/logs/gateway.err.log 2>/dev/null | grep -i "error" | grep -v "pairing required" || true)

if [ "$PAIRING_FAILS" -gt 0 ]; then
  echo -e "\${YELLOW}Notice: Found $PAIRING_FAILS 'pairing required' connection attempts in the last 50 lines (likely normal background noise/probe).\${NC}"
fi

if [ -z "$REAL_ERRORS" ]; then
  echo -e "\${GREEN}No actionable errors found in last 50 lines.\${NC}"
else
  echo -e "\${RED}Found actionable errors:\${NC}"
  echo "$REAL_ERRORS" | head -n 3
  echo "..."
fi`;

content = content.replace(oldLogCheck, newLogCheck);
fs.writeFileSync('/Users/mfethe/openclaw-shared/workspace/agents/macklemore/scripts/run_all.sh', content);
