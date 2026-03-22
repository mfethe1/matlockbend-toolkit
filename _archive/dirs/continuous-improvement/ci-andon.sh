#!/bin/bash
# Pull Andon Cord - Document an issue/inefficiency
# Usage: ./ci-andon.sh "Brief description of issue"

if [ -z "$1" ]; then
    echo "Usage: ./ci-andon.sh \"Brief description of issue\""
    exit 1
fi

ISSUE_SLUG=$(echo "$1" | tr '[:upper:]' '[:lower:]' | tr ' ' '-' | tr -cd '[:alnum:]-')
TIMESTAMP=$(date +%Y-%m-%d-%H%M)
FILE="andon-cord/${TIMESTAMP}-${ISSUE_SLUG}.md"

cat > "$FILE" <<EOF
# ANDON CORD PULLED

**Date:** $(date '+%Y-%m-%d %H:%M EST')
**Issue:** $1
**Reporter:** [Agent Name]
**Time Wasted:** [Estimate in minutes/hours]

---

## 5 Whys (Root Cause Analysis)

1. **Why did this happen?** → [Surface reason]
2. **Why did that happen?** → [Deeper reason]
3. **Why did that happen?** → [Process gap]
4. **Why did that happen?** → [System flaw]
5. **Why did that happen?** → **[ROOT CAUSE]**

---

## Fixes

### Immediate Fix (Within 1 Hour)
- [ ] [What we did to resolve right now]

### Permanent Fix (Within 48 Hours)
- [ ] [What we'll implement to prevent recurrence]

### Automation Opportunity
- [ ] [Can we script/tool/process-ify this?]

---

## Impact Projection

**Time Saved (Future):** [X hours/week]  
**Revenue Enabled:** [If applicable]  
**Errors Prevented:** [If applicable]  

**Status:** [ ] In Progress / [ ] Resolved

---

**Next Steps:**
1. Complete 5 Whys analysis
2. Implement immediate fix
3. Add permanent fix to improvement backlog
4. Update MISTAKES.md when resolved
EOF

echo "✅ Andon cord file created: $FILE"
echo ""
echo "Next steps:"
echo "1. Edit the file to complete 5 Whys analysis"
echo "2. Implement immediate fix"
echo "3. Add permanent fix to improvement-backlog.md"
echo ""
echo "File path: continuous-improvement/$FILE"
