#!/usr/bin/env bash
set -euo pipefail

# JiraFlow local dev bootstrap (macOS/Linux)
# - Creates/updates a local virtualenv pinned to a supported Python (3.11/3.12)
# - Installs the project in editable mode with dev extras
#
# Why: the repo currently targets Python <3.14 (FastAPI/Pydantic ecosystem stability).

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_DIR="${REPO_ROOT}/.venv"
PYTHON_VERSION="${PYTHON_VERSION:-3.12}"

cd "$REPO_ROOT"

if ! command -v uv >/dev/null 2>&1; then
  echo "ERROR: uv is required. Install: https://docs.astral.sh/uv/" >&2
  exit 1
fi

echo "[dev-venv] Creating/updating venv at: $VENV_DIR (python=$PYTHON_VERSION)"
uv venv --python "$PYTHON_VERSION" "$VENV_DIR"

# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

echo "[dev-venv] Installing dev deps (editable)"
uv pip install -e ".[dev]"

echo "[dev-venv] Done. Activate with: source .venv/bin/activate"