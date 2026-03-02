#!/bin/bash
if grep -q "refresh token has already been used" /Users/mfethe/.openclaw/logs/gateway.err.log; then echo "Alert: Codex OAuth token needs re-authentication"; fi
