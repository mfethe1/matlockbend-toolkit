#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../self_improvement/memu"
docker compose down
