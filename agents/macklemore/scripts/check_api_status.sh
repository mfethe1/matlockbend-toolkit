#!/bin/bash
# Check status of major LLM providers

echo "=== LLM API Status ==="
echo -n "Anthropic (Claude): "
curl -sL https://status.claude.com/api/v2/status.json | jq -r '.status.description // "Unknown"'
echo -n "OpenAI: "
curl -sL https://status.openai.com/api/v2/status.json | jq -r '.status.description // "Unknown"'
