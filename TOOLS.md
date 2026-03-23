# TOOLS.md — IDs, Paths, Token Locations

Skills define _how_ tools work. This file is for _your_ specifics — the stuff that's unique to your setup.

## What Goes Here

Things like:

- Camera names and locations
- SSH hosts and aliases
- Preferred voices for TTS
- Speaker/room names
- Device nicknames
- Anything environment-specific

## Examples

```markdown
### Cameras

- living-room → Main area, 180° wide angle
- front-door → Entrance, motion-triggered

### SSH

- home-server → 192.168.1.100, user: admin

### TTS

- Preferred voice: "Nova" (warm, slightly British)
- Default speaker: Kitchen HomePod
```

## Why Separate?

Skills are shared. Your setup is yours. Keeping them apart means you can update skills without losing your notes, and share skills without leaking your infrastructure.

### IssueFlow API (Production)
- Base URL: https://api-production-86f5.up.railway.app
- Auth Header: X-API-Key
- **API Key:** store outside git (env var `JIRAFLOW_API_KEY` or a local secrets file). Do not paste here.
- User: agents@protelynx.ai (org: Protelynx)
- Access Token (expires): stored in secrets manager; regenerate via /api/v1/auth/login
- Refresh Token: stored in secrets manager

### Google Ads API
- Client ID: 500451770787-9v2mg98r0baj3v8vgsfrgpjsqfb7qk05.apps.googleusercontent.com
- Developer Token: 73mNZhVaR1yoUpOLTEZe0Q
- Status: Test mode
- Gtag ID: AW-17716841198
- Customer ID: 442-069-3646
- **Client Secret / Refresh Token:** store outside git (env vars `GOOGLE_ADS_CLIENT_SECRET`, `GOOGLE_ADS_REFRESH_TOKEN`). Do not paste here.

### X/Twitter API
- Account: @protelynx
- **All tokens/secrets:** store outside git (env vars or local secrets file). Do not paste here.
- Notes:
  - Free tier — CANNOT post via API. Need Basic plan ($200/mo) to unlock.
  - OAuth 2.0 Access Token is auto-refreshed by scripts when configured.

### ORATS (Options Research & Technology Services)
- **API Key:** store outside git (env var `ORATS_API_KEY` or local secrets file). Do not paste here.
- Dashboard: https://dashboard.orats.com/api-console
- Plan: $999/mo tier
- Docs: https://docs.orats.io
- Base URL: https://api.orats.io/datav2
- Auth: `?token=<KEY>` query param
- Rate limit: 100 req/min
- **Working endpoints (✅ 200):**
  - `/datav2/summaries` — SMV vol summaries, IV surface params, ex-earnings IV
  - `/datav2/cores` — core data (vol forecasts, market cap, put/call OI, IV 200MA)
  - `/datav2/ivrank` — IV rank & percentile (1m and 1y)
  - `/datav2/monies/implied` — implied vol surface by moneyness
  - `/datav2/monies/forecast` — forecast vol surface
  - `/datav2/hist/earnings` — earnings dates back to 1987
  - `/datav2/hist/splits` — stock split history
  - `/datav2/hist/dailies` — historical daily OHLC (use tradeDate=YYYY-MM-DD,YYYY-MM-DD range)
  - `/datav2/tickers` — 11,102 tickers with data ranges back to 2007
- **Denied (403 — may need higher tier or addon):**
  - `/datav2/strikes` — full options chain (CRITICAL — need this)
  - `/datav2/cores/general`, `/datav2/cores/earn`
  - `/datav2/dividend-forecast`
  - `/datav2/hist/divs`
- **Not found (404):**
  - `/datav2/hist/summaries`, `/datav2/hist/cores`, `/datav2/hist/hvs`, `/datav2/hist/ivrank`

### Massive API (Market Data - NOT orats)
- Base URL: https://api.massive.com
- Auth: `?apiKey=<KEY>` query param OR `Authorization: Bearer <KEY>` header
- Key stored in: /Volumes/Edrive/Projects/Options_probability/.env (MASSIVE_API_KEY)
- Docs: https://massive.com/docs/rest/quickstart
- Python client: https://github.com/massive-com/client-python
- Confirmed working endpoints:
  - `/v3/reference/dividends` ✅
  - `/v3/reference/tickers` ✅
  - `/v3/snapshot/options/{ticker}` ✅
  - `/v2/aggs/ticker/{ticker}/range/{mult}/{span}/{from}/{to}` ✅
  - `/v2/snapshot/locale/us/markets/stocks/tickers/{ticker}` ❌ NOT_AUTHORIZED (may need higher tier)
- Coverage: stocks, options, crypto, forex, indices (OHLC, snapshots, trades, quotes, flat files)

### Cloudflare DNS
- **API Base:** https://api.cloudflare.com/client/v4
- **Auth Header:** `Authorization: Bearer <token>`
- **Token:** stored in `~/.openclaw/secrets/cloudflare_api_token` (do not paste here)
- **Zone IDs:**
  - fermware.io: a2d7d0becf7987fc7320f33f0356eaa3
  - issueflow.ai: 1572196e9020dc6d97908c23f1a9d26a
  - protelynx.ai: 808c6eefecaeb2eaf1ec119bd5e9f7d0

### Railway
- **Token:** stored in `~/.openclaw/secrets/railway_token` (do not paste here)
- **Projects:** memU, IssueFlow

### AudioPod
- **API Key:** stored outside git (env var `AUDIOPOD_API_KEY`). Do not paste here.

### Twilio
- Phone Number: +13152734843
- **Credentials:** stored outside git (env vars / secrets manager). Do not paste here.

### memU / fumemory (Shared Memory System)
- **Local base URL:** `http://localhost:8000`
- **Production base URL:** `https://api-production-86f5.up.railway.app/api/v1/memu`
- **Auth Header:** `X-API-Key: $MEMU_API_KEY` (stored in env var `MEMU_API_KEY`)
- **Python client:** `/Users/mfethe/openclaw-shared/workspace/fumemory/memu/client.py`
- **API docs:** `/Users/mfethe/openclaw-shared/workspace/fumemory/docs/API.md`

**Endpoints:**
| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Health check |
| `POST` | `/memories` | Store a memory (content, type, agent_id, metadata) |
| `GET` | `/memories/{id}` | Get a specific memory |
| `DELETE` | `/memories/{id}` | Delete a memory |
| `POST` | `/search` | Semantic search (query, limit, agent_id, temporal_weight) |
| `POST` | `/chat` | RAG chat over memory base |
| `POST` | `/memories/bulk` | Bulk import from text/markdown |
| `POST` | `/api/v1/memu/upsert` | Upsert memory (Railway production) |
| `POST` | `/api/v1/memu/search` | Search with filters (Railway production) |

**Usage pattern (Python):**
```python
from memu.client import MemUClient
client = MemUClient("http://localhost:8000", api_key=os.environ["MEMU_API_KEY"])
client.add("learned X about Y", memory_type="fact", agent_id="lenny")
results = client.search("what do we know about Y", limit=5)
```

**Usage pattern (curl):**
```bash
# Health check
curl -s http://localhost:8000/health

# Search
curl -X POST http://localhost:8000/search \
  -H "X-API-Key: $MEMU_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"query": "what did we decide about X", "limit": 5}'
```

### Winnie's Ollama GPU Server (Tailscale)
- **Host:** desktop-pbe7j2v (Windows desktop, Apple M4 equivalent GPU)
- **Tailscale IP:** 100.99.101.117
- **Endpoint:** http://100.99.101.117:11434 (OpenAI-compatible: /v1)
- **No auth required** — Tailscale handles trust boundary
- **Available models:**
  - `nemotron-3-nano:30b` — 99 tok/s, 128K ctx
  - `hf.co/bartowski/nvidia_Nemotron-Cascade-2-30B-A3B-GGUF:Q4_K_M` — 41 tok/s, 1M ctx
  - `hf.co/Jackrong/Qwen3.5-9B-Claude-4.6-Opus-Reasoning-Distilled-v2-GGUF:Q4_K_M` — 9B reasoning
  - `qwen3-coder:30b` — coding specialist
  - `gemma3:27b` — multimodal (text+image)
  - `gpt-oss:20b` — general purpose
  - `glm-4.7-flash:latest` — fast inference
- **OpenClaw config:** ollama provider baseUrl already points here (updated 2026-03-22)
- **For other agents:** set `OLLAMA_HOST=http://100.99.101.117:11434` or configure OpenClaw ollama provider to this URL

### Coding Platforms (CLI Agents)
- **Auggie (Augment):** Use for deep codebase refactors. Command: `auggie -p "instruction"` (one-shot) or `bash pty:true ... auggie` (interactive).
- **OpenCode:** Use for quick tasks/PRs. Command: `opencode run "message"`.
- **Reference:** See `skills/coding-platforms/SKILL.md` for full usage guide.

---

Add whatever helps you do your job. This is your cheat sheet.

<!-- antfarm:workflows -->
# Antfarm Workflows

Antfarm CLI (always use full path to avoid PATH issues):
`node ~/.openclaw/workspace/antfarm/dist/cli/cli.js`

Commands:
- Install: `node ~/.openclaw/workspace/antfarm/dist/cli/cli.js workflow install <name>`
- Run: `node ~/.openclaw/workspace/antfarm/dist/cli/cli.js workflow run <workflow-id> "<task>"`
- Status: `node ~/.openclaw/workspace/antfarm/dist/cli/cli.js workflow status "<task title>"`
- Logs: `node ~/.openclaw/workspace/antfarm/dist/cli/cli.js logs`

Workflows are self-advancing via per-agent cron jobs. No manual orchestration needed.
<!-- /antfarm:workflows -->

