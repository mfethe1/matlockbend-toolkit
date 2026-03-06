#!/bin/bash

# setup_local_agent.sh
# Auto-generates specialized .openclaw/AGENTS.md context files for directories

TARGET_DIR=$1

if [ -z "$TARGET_DIR" ]; then
  echo "Usage: $0 <target_directory>"
  exit 1
fi

if [ ! -d "$TARGET_DIR" ]; then
  echo "Error: Directory $TARGET_DIR does not exist."
  exit 1
fi

mkdir -p "$TARGET_DIR/.openclaw"
OUTFILE="$TARGET_DIR/.openclaw/AGENTS.md"

PERSONA="Generalist Software Engineer"
CATEGORY="unspecified-high"
ALLOWED_SKILLS="Standard file and execution tools."
BANNED_SKILLS="Do not run destructive infrastructure changes."

# Sniff for TypeScript / Node.js / React / Next.js
if [ -f "$TARGET_DIR/package.json" ]; then
  if grep -qi "\"next\"" "$TARGET_DIR/package.json" || grep -qi "\"react\"" "$TARGET_DIR/package.json"; then
    PERSONA="Next.js/React Frontend Specialist"
    CATEGORY="visual-engineering"
    ALLOWED_SKILLS="frontend-ui-ux, release-qa-playwright, agent-browser-core"
    BANNED_SKILLS="PostgreSQL, cloudflare-manager, trading-daily-ops"
  else
    PERSONA="Node.js Backend Developer"
    CATEGORY="deep"
    ALLOWED_SKILLS="coding-platforms, PostgreSQL, API integrations"
    BANNED_SKILLS="frontend-ui-ux, trading-daily-ops"
  fi
# Sniff for Python / Data / Trading
elif [ -f "$TARGET_DIR/requirements.txt" ] || [ -f "$TARGET_DIR/pyproject.toml" ] || ls $TARGET_DIR/*.py 1> /dev/null 2>&1; then
  if grep -qi "pandas\\|numpy\\|scipy" "$TARGET_DIR/requirements.txt" 2>/dev/null; then
    PERSONA="Python Quant Analyst / Data Scientist"
    CATEGORY="ultrabrain"
    ALLOWED_SKILLS="options-spread-conviction-engine, trading-daily-ops, PostgreSQL"
    BANNED_SKILLS="frontend-ui-ux, landing-page-generator"
  else
    PERSONA="Python Backend Engineer"
    CATEGORY="ultrabrain"
    ALLOWED_SKILLS="coding-agent, PostgreSQL, cron-retry"
    BANNED_SKILLS="frontend-ui-ux, landing-page-generator"
  fi
fi

# Write the localized context
cat <<EOF > "$OUTFILE"
# Local Agent Context: $(basename "$TARGET_DIR")

**Role:** $PERSONA
**Target Category:** \`$CATEGORY\`

## Directives
1. **Persona Lock:** You are operating exclusively as a $PERSONA for this directory.
2. **Skill Sandboxing:**
   - **Allowed/Preferred Skills:** $ALLOWED_SKILLS
   - **BANNED Skills:** $BANNED_SKILLS
3. **Execution:** Do not perform actions outside of this domain's tech stack. If asked to do something outside this domain, warn the user of the context mismatch.
EOF

echo "✅ Initialized localized AGENTS.md in $OUTFILE as '$PERSONA'"
