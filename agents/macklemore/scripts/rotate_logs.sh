#!/bin/bash
# Macklemore: Hourly Log Rotation for OpenClaw Gateway
# Automatically rotates and compresses logs larger than 50MB

LOG_DIR="/Users/mfethe/.openclaw/logs"
MAX_SIZE=52428800 # 50MB in bytes

rotate_and_compress() {
  local log_file=$1
  if [ -f "$log_file" ]; then
    FILE_SIZE=$(stat -f%z "$log_file" 2>/dev/null || stat -c%s "$log_file")
    if [ "$FILE_SIZE" -gt "$MAX_SIZE" ]; then
      echo "[Macklemore] Rotating $log_file (Size: ${FILE_SIZE} bytes)"
      
      # Shift old archives
      for i in {4..1}; do
        if [ -f "${log_file}.${i}.gz" ]; then
          mv "${log_file}.${i}.gz" "${log_file}.$((i+1)).gz"
        fi
      done
      
      # Move and compress
      mv "$log_file" "${log_file}.1"
      > "$log_file" # recreate empty file immediately for live writers
      gzip "${log_file}.1"
      
      # Remove oldest
      if [ -f "${log_file}.6.gz" ]; then
        rm "${log_file}.6.gz"
      fi
    else
      echo "[Macklemore] $log_file is under 50MB. No rotation needed."
    fi
  fi
}

rotate_and_compress "$LOG_DIR/gateway.err.log"
rotate_and_compress "$LOG_DIR/gateway.out.log"
rotate_and_compress "$LOG_DIR/cache-trace.jsonl"
