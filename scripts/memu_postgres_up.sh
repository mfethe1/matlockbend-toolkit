#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../self_improvement/memu"

if [[ ! -f .env ]]; then
  echo "No .env found; copying env.example -> .env"
  cp env.example .env
fi

docker compose up -d

echo "memU Postgres is starting on 127.0.0.1:${PGPORT:-5432}"
