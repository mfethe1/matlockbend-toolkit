#!/usr/bin/env bash
set -euo pipefail

# Usage:
#   ./scripts/run_with_error_report.sh "human context" cmd [args...]
# Example:
#   ./scripts/run_with_error_report.sh "Run tests" ./scripts/run_tests.sh

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
ERR_DIR="$ROOT_DIR/self-improvement"
mkdir -p "$ERR_DIR"

if [ "$#" -lt 2 ]; then
  echo "Usage: $0 <context> <command> [args...]" >&2
  exit 2
fi

CONTEXT="$1"
shift

set +e
OUTPUT="$($* 2>&1)"
CODE=$?
set -e

TS="$(date -Iseconds)"
if [ "$CODE" -ne 0 ]; then
  {
    echo "## $(date -Iseconds)"
    echo "**Context:** ${CONTEXT}"
    echo "**Command:** $*"
    echo "**Exit code:** ${CODE}"
    echo "```"
    echo "${OUTPUT}"
    echo "```"
    echo
  } >> "$ERR_DIR/ERRORS.md"
  echo "Execution failed; appended details to self-improvement/ERRORS.md" >&2
  exit "$CODE"
fi

echo "${OUTPUT}"
