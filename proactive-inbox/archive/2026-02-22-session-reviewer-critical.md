## Finding: memU API returning 401 Unauthorized (Auth Key Expired) / Priority: critical / Source: /home/michael-fethe/.openclaw/workspace/memory/2026-02-21.md / Action: Rotate memU API key via /api/v1/auth/api-keys and propagate to ~/.openclaw/secrets/memu_api_key. This is blocking shared memory access for all agents.

## Finding: BuildBid cost database missing civil/infrastructure categories / Priority: critical / Source: /home/michael-fethe/.openclaw/workspace/memory/2026-02-21.md / Action: Expand src/lib/cost-database.ts with civil/infrastructure categories (sewer, paving, storm drain, etc.) to support the Creek Park municipal project demo. Current residential-only logic produces inaccurate bids ($480k vs $1.5M+).

## Finding: Sub-agent spawning failed: 1008 pairing required / Priority: high / Source: /home/michael-fethe/.openclaw/workspace/memory/2026-02-21.md / Action: Resolve gateway pairing error to restore autonomous sub-agent execution capability, which is currently blocking complex multi-step tasks.

## Finding: OpenClaw browser control service down / Priority: high / Source: /home/michael-fethe/.openclaw/workspace/memory/2026-02-20.md / Action: Restart or troubleshoot the browser control service to enable browser automation tools, which are currently unavailable for research and UI testing.

## Finding: memU /search and /store/search route/input contract drift / Priority: medium / Source: /home/michael-fethe/.openclaw/workspace/memory/2026-02-20.md / Action: Deploy Winnie's hardening patch to restore legacy route aliases (/api/v1/memu/*) and improve 422 error handling for search input validation.
