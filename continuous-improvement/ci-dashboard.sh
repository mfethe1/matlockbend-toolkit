#!/bin/bash
# Continuous Improvement Dashboard
# Usage: ./ci-dashboard.sh

echo "🔄 CONTINUOUS IMPROVEMENT DASHBOARD"
echo "======================================"
echo ""

# This week's stats (Monday to now)
WEEK_START=$(date -v-Mon +%Y-%m-%d 2>/dev/null || date -d 'last Monday' +%Y-%m-%d 2>/dev/null || date +%Y-%m-%d)
WEEK_ANDON=$(find andon-cord/ -type f -name "${WEEK_START:0:7}*.md" 2>/dev/null | wc -l | tr -d ' ')
WEEK_WINS=$(find wins/ -type f -name "${WEEK_START:0:7}*.md" 2>/dev/null | wc -l | tr -d ' ')

echo "📊 This Week (since $WEEK_START):"
echo "   Andon Cords Pulled: $WEEK_ANDON"
echo "   Wins Captured: $WEEK_WINS"
echo "   Automations Shipped: [Track in improvement-backlog.md]"
echo ""

# All-time stats
TOTAL_ANDON=$(find andon-cord/ -type f -name "*.md" 2>/dev/null | wc -l | tr -d ' ')
TOTAL_WINS=$(find wins/ -type f -name "*.md" 2>/dev/null | wc -l | tr -d ' ')
TOTAL_RETROS=$(find retrospectives/ -type f -name "*.md" 2>/dev/null | wc -l | tr -d ' ')

echo "📈 All-Time Stats:"
echo "   Total Andon Cords: $TOTAL_ANDON"
echo "   Total Wins: $TOTAL_WINS"
echo "   Total Retrospectives: $TOTAL_RETROS"
echo ""

# Improvement backlog preview
echo "🎯 Top Priorities (improvement-backlog.md):"
if [ -f "improvement-backlog.md" ]; then
    grep -A 1 "^|" improvement-backlog.md | head -n 5
else
    echo "   [Backlog empty - add items as Andon Cords are pulled]"
fi
echo ""

# Recent activity
echo "🕒 Recent Activity:"
echo ""
echo "   Latest Andon Cords:"
ls -t andon-cord/*.md 2>/dev/null | head -n 3 | while read file; do
    echo "   - $(basename "$file")"
done
[ $TOTAL_ANDON -eq 0 ] && echo "   [No Andon cords yet]"

echo ""
echo "   Latest Wins:"
ls -t wins/*.md 2>/dev/null | head -n 3 | while read file; do
    echo "   - $(basename "$file")"
done
[ $TOTAL_WINS -eq 0 ] && echo "   [No wins captured yet]"

echo ""
echo "======================================"
echo "Run './ci-andon.sh \"issue\"' to pull Andon cord"
echo "Run './ci-win.sh \"success\"' to capture win"
