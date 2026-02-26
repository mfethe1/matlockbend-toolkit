#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

log(){ echo "[self-imprv] $*"; }

log "running councils"
python3 "$ROOT_DIR/scripts/self_improvement_councils.py" all | tee "$ROOT_DIR/self-improvement/reports/self-improvement-council-$(date +%Y%m%d-%H%M%S).txt"

log "running tiered test suite"
"$ROOT_DIR/scripts/run_tiered_tests.sh" all

log "self-improvement cycle complete"
