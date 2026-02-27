#!/usr/bin/env bash
# embed_fallback.sh — Get embeddings with automatic fallback
# Usage: echo "text to embed" | bash tools/embed_fallback.sh
# Returns JSON array of floats on stdout
# Tries: OpenAI → Ollama nomic-embed-text → Ollama mxbai-embed-large
set -euo pipefail

TEXT=$(cat)
if [ -z "$TEXT" ]; then echo "Error: no input text" >&2; exit 1; fi

# Try OpenAI first
if [ -n "${OPENAI_API_KEY:-}" ]; then
  RESP=$(curl -s --max-time 5 https://api.openai.com/v1/embeddings \
    -H "Authorization: Bearer $OPENAI_API_KEY" \
    -H "Content-Type: application/json" \
    -d "$(python3 -c 'import json,sys; print(json.dumps({"model":"text-embedding-3-small","input":sys.argv[1]}))' "$TEXT")" 2>/dev/null || true)
  
  if echo "$RESP" | python3 -c 'import sys,json; d=json.load(sys.stdin); print(json.dumps(d["data"][0]["embedding"]))' 2>/dev/null; then
    echo '{"provider":"openai","model":"text-embedding-3-small","dims":1536}' >&2
    exit 0
  fi
  echo "OpenAI failed, falling back to Ollama" >&2
fi

# Try Ollama nomic-embed-text
for MODEL in nomic-embed-text mxbai-embed-large; do
  RESP=$(curl -s --max-time 10 http://localhost:11434/api/embeddings \
    -d "$(python3 -c 'import json,sys; print(json.dumps({"model":sys.argv[1],"prompt":sys.argv[2]}))' "$MODEL" "$TEXT")" 2>/dev/null || true)
  
  if echo "$RESP" | python3 -c 'import sys,json; d=json.load(sys.stdin); print(json.dumps(d["embedding"]))' 2>/dev/null; then
    echo "{\"provider\":\"ollama\",\"model\":\"$MODEL\"}" >&2
    exit 0
  fi
done

echo "All embedding providers failed" >&2
exit 1
