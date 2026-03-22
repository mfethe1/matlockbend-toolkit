# Multi-Gateway Dashboard

## What this does
- Reads agent status JSON files from:
  - `/Volumes/Edrive/Projects/agent-coordination/status`
- Reads backlog from:
  - `/Volumes/Edrive/Projects/agent-coordination/BACKLOG.md`
- Renders all lanes plus backlog in a single HTML page.
- Adds cross-gateway health cards from a registry:
  - `/Volumes/Edrive/Projects/agent-coordination/standards/multi-gateway-monitoring.json`
- Adds `/api/status` and `/api/cluster` JSON APIs for integrations.

## Run
```bash
python3 /home/michael-fethe/.openclaw/workspace/dashboard/server.py
```

The service binds to `0.0.0.0:8088` by default, so it is accessible on Tailscale peers.

## Configure remote hosts
1. Install this dashboard on each host that should be visible.
2. Set each host’s entry in `standards/multi-gateway-monitoring.json` to that host’s dashboard URL.
3. Restart dashboard or wait for 30s auto-refresh.

## API examples
- `GET /api/status` → full agents + gateway health + memU gate snapshot.
- `GET /api/cluster` → same as `/api/status` with backlog + timestamp.