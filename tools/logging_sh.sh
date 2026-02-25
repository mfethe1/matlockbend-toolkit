#!/usr/bin/env bash
# shell helper: log_event <event> <level> <message>
log_event() {
  local event="$1"; shift
  local level="$1"; shift
  local message="$*"
  python3 /Users/mfethe/openclaw-shared/workspace/tools/logging_infra.py log \
    --event "$event" --level "$level" --message "$message" --payload '{}'
}
