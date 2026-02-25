#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR/fumemory"

# Deploy gate: fail fast unless authenticated valid /search-text calls remain 200.
python -m pytest -q tests/test_search_text_contract.py
