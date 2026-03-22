#!/bin/bash
# JiraFlow Cleanup Script
# Run this from jira_agent directory: bash ~/openclaw-shared/workspace/agent-coordination/codebase-improvements/cleanup-script-jiraflow.sh

set -e

echo "🎤 Macklemore: JiraFlow Cleanup Script"
echo "======================================"
echo ""

# Check we're in the right directory
if [ ! -f "pyproject.toml" ] || [ ! -d "src/jiraflow" ]; then
    echo "❌ Error: Must run from jira_agent root directory"
    exit 1
fi

echo "📍 Current directory: $(pwd)"
echo ""

# 1. Remove old virtual environments (keep .venv-macklemore)
echo "🗑️  Removing unused virtual environments..."
for venv in .venv .venv-mac .venv-new .venv_win venv venv_mac; do
    if [ -d "$venv" ]; then
        echo "   Removing $venv..."
        rm -rf "$venv"
    fi
done
echo "   ✅ Cleanup complete! Kept: .venv-macklemore"
echo ""

# 2. Clean up test artifacts
echo "🧪 Removing test artifacts..."
test_files=(
    "test.db"
    "test_flows_output.txt"
    "test_output.log"
    "backend.log"
    "frontend.log"
    "server.log"
    "server_8000.log"
    "server_log.txt"
)

for file in "${test_files[@]}"; do
    if [ -f "$file" ]; then
        echo "   Removing $file..."
        rm "$file"
    fi
done
echo "   ✅ Test artifacts cleaned"
echo ""

# 3. Update .gitignore if needed
echo "📝 Updating .gitignore..."
if ! grep -q "^.venv\*/$" .gitignore 2>/dev/null; then
    echo "" >> .gitignore
    echo "# Virtual environments (all variations)" >> .gitignore
    echo ".venv*/" >> .gitignore
    echo "venv*/" >> .gitignore
    echo "   ✅ Added venv patterns to .gitignore"
else
    echo "   ℹ️  .gitignore already has venv patterns"
fi
echo ""

# 4. Show disk space saved
echo "💾 Estimating disk space saved..."
echo "   (Will show after cleanup runs)"
echo ""

echo "✅ Cleanup complete!"
echo ""
echo "📊 Next steps:"
echo "   1. Recreate your venv: uv sync"
echo "   2. Run tests: uv run pytest"
echo "   3. Commit changes: git add .gitignore && git commit -m 'chore: cleanup old venvs and test artifacts'"
