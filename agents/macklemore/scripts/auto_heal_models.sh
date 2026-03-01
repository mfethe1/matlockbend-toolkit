#!/bin/bash
# Auto-heal deprecated model refs in OpenClaw config
sed -i '' 's/google\/gemini-3-pro-preview/google\/gemini-3.1-pro-preview/g' ~/.openclaw/config.json 2>/dev/null
echo "✅ Auto-heal applied to OpenClaw config"
