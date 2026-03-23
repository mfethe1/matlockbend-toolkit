#!/bin/bash
# Check status and latency of major LLM providers and core infrastructure APIs with retries

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${YELLOW}=== LLM API Status & Latency ===${NC}"

# Helper function with retry logic
fetch_with_retry() {
    local max_attempts=3
    local url=$1
    local attempt=1
    local result=""
    while [ $attempt -le $max_attempts ]; do
        result=$(curl -sL --max-time 5 "$url" 2>/dev/null)
        if [ $? -eq 0 ] && [ -n "$result" ]; then
            echo "$result"
            return 0
        fi
        sleep 1
        attempt=$((attempt + 1))
    done
    return 1
}

# Anthropic
ANTHROPIC_STATUS=$(fetch_with_retry "https://status.claude.com/api/v2/status.json" | jq -r '.status.description // "Unknown"')
ANTHROPIC_TIME=$(curl -o /dev/null -s -w "%{time_total}\n" https://api.anthropic.com/)
echo -e "Anthropic (Claude): ${GREEN}${ANTHROPIC_STATUS:-Unknown}${NC} (${ANTHROPIC_TIME}s)"

# OpenAI
OPENAI_STATUS=$(fetch_with_retry "https://status.openai.com/api/v2/status.json" | jq -r '.status.description // "Unknown"')
OPENAI_TIME=$(curl -o /dev/null -s -w "%{time_total}\n" https://api.openai.com/v1/models)
echo -e "OpenAI: ${GREEN}${OPENAI_STATUS:-Unknown}${NC} (${OPENAI_TIME}s)"

echo -e "\n${YELLOW}=== Core Infrastructure ===${NC}"

# memU Railway
MEMU_TIME=$(curl -o /dev/null -s -w "%{time_total}\n" --max-time 5 https://api-production-86f5.up.railway.app/health)
if [ "$?" -eq 0 ] && [ $(echo "$MEMU_TIME < 5.0" | bc -l) -eq 1 ]; then
    echo -e "memU API (Railway): ${GREEN}Online${NC} (${MEMU_TIME}s)"
else
    echo -e "memU API (Railway): ${RED}Offline / Timeout${NC}"
fi

# GitHub
GH_TIME=$(curl -o /dev/null -s -w "%{time_total}\n" --max-time 5 https://api.github.com/zen)
if [ "$?" -eq 0 ]; then
    echo -e "GitHub API: ${GREEN}Online${NC} (${GH_TIME}s)"
else
    echo -e "GitHub API: ${RED}Offline / Timeout${NC}"
fi
