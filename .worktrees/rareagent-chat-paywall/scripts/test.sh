#!/usr/bin/env bash
set -euo pipefail

# JiraFlow: convenience test wrapper.
#
# Delegates to ./scripts/run_tests_uv.sh which:
# - creates/uses a pinned-Python uv venv (default: PYTHON_VERSION=3.12)
# - syncs dev deps (pytest-asyncio, etc.)
# - runs pytest
#
# Usage:
#   ./scripts/test.sh                 # run all tests
#   ./scripts/test.sh -q tests/core   # run a subset
#   PYTHON_VERSION=3.13 ./scripts/test.sh

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec "${ROOT_DIR}/scripts/run_tests_uv.sh" "$@"
