#!/bin/bash
echo "Testing cron model configurations..."
# simple test to check if cron models are valid
BAD_MODELS=$(openclaw cron list | grep -i "google/gemini-3.1-pro-custom-tools" | awk '{print $1}')
for id in $BAD_MODELS; do
  if [ ${#id} -eq 36 ]; then
    echo "Fixing cron job $id..."
    openclaw cron edit "$id" --model google/gemini-3.1-pro-preview
  fi
done
echo "Model validation complete."
