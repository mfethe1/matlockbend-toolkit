# Logging Infrastructure

## Structured event logging
- Per-event JSONL: `data/logs/<event>.jsonl`
- Unified stream: `data/logs/all.jsonl`
- ISO timestamps on every event
- Secret redaction before write

### Python
```python
from tools.logging_py import log_event
log_event("api_call", "info", "request complete", {"path": "/v1/x"})
```

### Node.js
```js
import { logEvent } from './tools/logging_js.mjs';
logEvent('api_call', 'info', 'request complete', { path: '/v1/x' });
```

### Shell
```bash
source /Users/mfethe/openclaw-shared/workspace/tools/logging_sh.sh
log_event api_call info "request complete"
```

## CLI
`python3 tools/logging_infra.py <command>`

- `log --event E --level L --message M --payload '{}'`
- `view --event E --level L --contains S --start ISO --end ISO --limit N --json`
- `ingest --raw-log-dir ~/.openclaw/logs`
- `rotate --max-mb 50 --keep 3`
- `archive --months-back 1`

## Nightly cron jobs
- `logging:nightly-ingest` (02:05)
- `logging:daily-rotation` (01:30, includes archive)

Both announce to monitoring channel only when meaningful changes/failures occur.
