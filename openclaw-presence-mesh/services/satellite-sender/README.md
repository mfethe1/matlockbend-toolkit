# satellite-sender

Pushes gateway heartbeat/status to Winnie hub endpoint.

## Run once
```bash
node services/satellite-sender/send_status.mjs
```

## Cron (every minute)
```bash
* * * * * cd /path/to/openclaw-presence-mesh && set -a && source services/satellite-sender/.env && set +a && node services/satellite-sender/send_status.mjs >> /tmp/mesh-sender.log 2>&1
```

## Linux systemd (recommended)
Create a timer/service that runs this every 15s-60s.
