#!/usr/bin/env bash
set -euo pipefail

# JiraFlow: reproducible test runner using uv + Python 3.12
# Why: macOS system Python may be 3.14+, but this project currently targets <3.14.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

PYTHON_VERSION="${PYTHON_VERSION:-3.12}"
VENV_DIR="${VENV_DIR:-.venv}"

if ! command -v uv >/dev/null 2>&1; then
  # Fallback: if uv isn't installed (common on fresh CI/macOS machines),
  # try to use an existing venv.
  if [[ -x "${ROOT_DIR}/${VENV_DIR}/bin/python" ]]; then
    echo "[jiraflow] uv not found; using existing venv: ${VENV_DIR}" >&2
    exec "${ROOT_DIR}/${VENV_DIR}/bin/python" -m pytest "$@"
  fi

  echo "ERROR: uv is not installed and no usable venv found at ${VENV_DIR}." >&2
  echo "Install uv via: brew install uv" >&2
  exit 1
fi

export UV_PROJECT_ENVIRONMENT="${VENV_DIR}"

echo "[jiraflow] Syncing dependencies (dev group) using Python ${PYTHON_VERSION} in ${VENV_DIR}"
# `uv sync` will create/update the project venv. Passing -p ensures we don't
# accidentally fall back to system Python (e.g. 3.11/3.14) and get inconsistent
# behavior across machines.
uv sync -p "${PYTHON_VERSION}" --group dev

echo "[jiraflow] Running pytest"
uv run -p "${PYTHON_VERSION}" pytest "$@"
