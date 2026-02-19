#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -lt 1 ]; then
  echo "Usage: video_intel_pipeline.sh <url1> [url2 ...]"
  exit 1
fi

python3 /Users/mfethe/openclaw-shared/workspace/trading/scripts/video_signal_extractor.py "$@"

echo "Done. Report written to trading/research/video_strategy_synthesis_$(date +%F).md"
