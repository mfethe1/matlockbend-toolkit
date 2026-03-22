#!/bin/bash
# Macklemore: Hourly Log Rotation for OpenClaw Gateway
# Automatically truncates and archives logs larger than 50MB

LOG_DIR="/Users/mfethe/.openclaw/logs"
MAX_SIZE=52428800 # 50MB in bytes

if [ -f "$LOG_DIR/gateway.err.log" ]; then
  FILE_SIZE=$(stat -f%z "$LOG_DIR/gateway.err.log" 2>/dev/null || stat -c%s "$LOG_DIR/gateway.err.log")
  if [ "$FILE_SIZE" -gt "$MAX_SIZE" ]; then
    echo "[Macklemore] Rotating gateway.err.log (Size: ${FILE_SIZE} bytes)"
    mv "$LOG_DIR/gateway.err.log" "$LOG_DIR/gateway.err.log.1"
    touch "$LOG_DIR/gateway.err.log"
    # Keeping only 1 backup
    if [ -f "$LOG_DIR/gateway.err.log.2" ]; then
      rm "$LOG_DIR/gateway.err.log.2"
    fi
  else
    echo "[Macklemore] gateway.err.log is under 50MB. No rotation needed."
  fi
fi

if [ -f "$LOG_DIR/gateway.out.log" ]; then
  FILE_SIZE=$(stat -f%z "$LOG_DIR/gateway.out.log" 2>/dev/null || stat -c%s "$LOG_DIR/gateway.out.log")
  if [ "$FILE_SIZE" -gt "$MAX_SIZE" ]; then
    echo "[Macklemore] Rotating gateway.out.log (Size: ${FILE_SIZE} bytes)"
    mv "$LOG_DIR/gateway.out.log" "$LOG_DIR/gateway.out.log.1"
    touch "$LOG_DIR/gateway.out.log"
  fi
fi
