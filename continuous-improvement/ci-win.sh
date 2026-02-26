#!/bin/bash
# Capture Win - Document a success
# Usage: ./ci-win.sh "Brief description of win"

if [ -z "$1" ]; then
    echo "Usage: ./ci-win.sh \"Brief description of win\""
    exit 1
fi

WIN_SLUG=$(echo "$1" | tr '[:upper:]' '[:lower:]' | tr ' ' '-' | tr -cd '[:alnum:]-')
TIMESTAMP=$(date +%Y-%m-%d-%H%M)
FILE="wins/${TIMESTAMP}-${WIN_SLUG}.md"

cat > "$FILE" <<EOF
# WIN CAPTURED

**Date:** $(date '+%Y-%m-%d %H:%M EST')
**Win:** $1
**Reporter:** [Agent Name]

---

## Why It Worked

### Key Success Factors
- [Factor 1]
- [Factor 2]
- [Factor 3]

### Context
- [What was the situation?]
- [What did we do differently?]
- [What was the result?]

---

## Replication Pattern

**Step-by-step to do this again:**
1. [Step 1]
2. [Step 2]
3. [Step 3]
4. [Step 4]

---

## Scaling Opportunity

**Can we automate/systematize this?**
- [How to do this 10x more frequently]
- [How to reduce effort while maintaining quality]
- [How to teach others to do this]

**Proposed systemization:**
- [ ] [Create template/playbook]
- [ ] [Build automation script]
- [ ] [Update process documentation]

---

## Knowledge Share

- [ ] Added to WINS.md
- [ ] Shared with team (Telegram/WhatsApp)
- [ ] Updated playbooks/documentation

**Status:** [ ] Captured / [ ] Systematized

---

**Next Steps:**
1. Complete "Why It Worked" analysis
2. Document replication pattern
3. Identify scaling opportunity
4. Update WINS.md
EOF

echo "✅ Win file created: $FILE"
echo ""
echo "Next steps:"
echo "1. Edit the file to analyze why it worked"
echo "2. Document replication pattern"
echo "3. Identify scaling opportunities"
echo "4. Update WINS.md when systematized"
echo ""
echo "File path: continuous-improvement/$FILE"
