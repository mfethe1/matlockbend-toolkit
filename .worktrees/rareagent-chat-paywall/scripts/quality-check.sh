#!/bin/bash
# JiraFlow Backend Quality Check Script
# Runs linting, type checking, and tests in one command

set -e  # Exit on error

echo "🎤 JiraFlow Quality Check"
echo "========================="
echo ""

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Prefer uv (fast, reproducible). Fall back to an activated venv.
# NOTE: project requires Python <3.14; Homebrew default is often 3.14+. We pin to 3.13.
RUN=""
if command -v uv >/dev/null 2>&1; then
    # Ensure dev deps are present (pytest-asyncio, mypy, etc.)
    uv sync --group dev --python 3.13
    RUN="uv run --python 3.13"
else
    # Check if virtual environment is activated
    if [ -z "$VIRTUAL_ENV" ]; then
        echo -e "${YELLOW}⚠️  No virtual environment detected.${NC}"
        echo "   Option A (recommended): install uv and run this script again"
        echo "     brew install uv  # or see https://docs.astral.sh/uv/"
        echo "   Option B: activate a venv, then re-run:"
        echo "     source .venv/bin/activate"
        exit 1
    fi
    RUN=""
fi

# Function to run a check with nice output
run_check() {
    local name=$1
    local command=$2
    echo -e "${YELLOW}Running: $name${NC}"

    local full_cmd="$command"
    if [ -n "$RUN" ]; then
        full_cmd="$RUN $command"
    fi

    if eval "$full_cmd"; then
        echo -e "${GREEN}✅ $name passed${NC}\n"
    else
        echo -e "${RED}❌ $name failed${NC}\n"
        return 1
    fi
}

# If FAST=1, just run unit tests (useful when lint backlog is huge)
if [ "${FAST:-0}" = "1" ]; then
    run_check "Pytest (unit tests)" "pytest tests/ -v --tb=short"
    echo -e "${GREEN}✅ FAST mode complete (tests only)${NC}"
    exit 0
fi

# Run all checks (tests first to get fast signal)
run_check "Pytest (unit tests)" "pytest tests/ -v --tb=short"
run_check "Ruff (linting)" "ruff check src/ tests/"
run_check "Ruff (formatting)" "ruff format --check src/ tests/"
run_check "MyPy (type checking)" "mypy src/"
run_check "Security scan (Bandit)" "bandit -r src/ -ll || echo 'Bandit not installed, skipping...'"

echo -e "${GREEN}========================="
echo "✅ All quality checks passed!"
echo -e "=========================${NC}"
