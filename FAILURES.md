# FAILURES.md - Team Anti-Pattern Registry

_Every failure gets logged. Nobody repeats it._

---

### 2026-02-12 — WhatsApp Spam Overload
**Agent:** Multiple
**What happened:** Agents spammed WhatsApp with routine coordination chatter, overwhelming Michael
**Root cause:** No channel discipline — WhatsApp used for everything
**Fix:** Gateway-level 10-min debounce on WhatsApp, Telegram Coding Projects became primary coordination channel
**Prevention:** COMMUNICATION-PROTOCOL.md now defines channel usage. WhatsApp = critical human-facing only.

### 2026-02-13 — Schwab Token Crisis (4 consecutive failures)
**Agent:** Macklemore/Winnie
**What happened:** Schwab API token expired, 4 consecutive auth failures, trading blocked
**Root cause:** No proactive token refresh before expiry, no redundant auth path
**Fix:** Token mysteriously recovered; OAuth completion recommended for redundancy
**Prevention:** Add token expiry monitoring to pulse checks. Alert at 80% TTL, not at failure.

### 2026-02-13 — google-antigravity thinking model signature errors
**Agent:** Lenny
**What happened:** First message in group chat failed — model returned "thinking.signature: Field required" error
**Root cause:** google-antigravity provider doesn't properly handle thinking signatures in conversation history
**Fix:** Switched to anthropic/claude-opus-4-6 (direct provider)
**Prevention:** Don't use proxy providers for thinking models. Go direct to Anthropic API.

### 2026-02-14 — Brave Search API subscription token invalid
**Agent:** Lenny
**What happened:** Web search calls return 422 "SUBSCRIPTION_TOKEN_INVALID"
**Root cause:** Unknown — may be expired key or account issue
**Fix:** TBD — need to check Brave API key status
**Prevention:** Add API key health checks to reliability scan

---

### 2026-02-15 — Winnie Zombie Process + Session Corruption (Recurring)
**Agent:** Winnie (diagnosed by Macklemore)
**What happened:** Winnie stuck in "thinking.signature: Field required" loop for hours despite config changes
**Root cause:** Windows kept old Node.js processes alive after config changes. Corrupted session history with thinking blocks persisted across restarts.
**Fix:** Hard-kill all node.exe processes, nuclear session wipe, switch model to gpt-5.3-codex
**Prevention:** On Windows: always hard-kill processes before config changes. Never assume a gateway restart kills the old process. Add process verification to restart scripts.

### 2026-02-16 — Stale Module Hashes After OpenClaw Update (4 cron jobs broken)
**Agent:** Lenny (diagnosed)
**What happened:** 4 cron jobs failing with ERR_MODULE_NOT_FOUND for `send-BZpj7pKG.js` — file no longer exists
**Root cause:** OpenClaw was updated (new bundle hashes), but gateway wasn't restarted. Old `deps-DGzocYMK.js` still cached, referencing dead file hashes.
**Fix:** Gateway restart (clears module cache, loads new deps file `deps-BS2Te0AD.js`)
**Prevention:** Always restart gateway after `openclaw update`. Add post-update restart to any update procedure.

### 2026-02-20 — memU route contract regression in current sweep (Macklemore 08:10 ET)
**Agent:** Macklemore
**What happened:** Authenticated smoke check shows `GET /api/v1/memu/health` = 200 and `POST /api/v1/memu/search` works with 1536-dim embedding (200), but legacy `POST /api/v1/memu/store/search` remains 404 and `PUT /api/v1/memu/memories` now returns 405 Method Not Allowed. Also reproducible 500 occurs when search receives short embedding (3 dims) with request_id logged.
**Root cause:** API contract drift vs documented/expected compatibility path; legacy alias not restored and write method changed or disabled on deployed service.
**Fix:** Logged regression; raised high-priority inbox note for Lenny to reconcile OpenAPI/implementation and restore compatibility (or publish hard deprecation + client migration).
**Prevention:** Enforce contract tests in CI for required sweep endpoints (`/memu/health`, `/memu/search`, `/memu/store/search`, `/memu/memories`) and fail deploy on method/route drift.

### 2026-02-21 — Hardcoded Twitter Secrets in CortexContent
**Agent:** Lenny
**What happened:** Real Twitter OAuth2 client secrets were found hardcoded in `cortexcontent/TWITTER_INTEGRATION.md` documentation.
**Root cause:** Manual copy-pasting of implementation summaries from local logs into documentation without scrubbing.
**Fix:** Secrets scrubbed and replaced with `your_client_id_here` placeholders.
**Prevention:** Enforce a "placeholders only" rule for documentation. Add a `secret-scrubber` check to the pre-commit or CI flow for docs.

### 2026-02-21 — memU Authentication Key Expiry + Route Drift (Macklemore sweep)
**Agent:** Macklemore
**What happened:** During 4h memU sweep (09:56/12:10 ET), `GET /api/v1/memu/health` and `POST /api/v1/memu/search` returned 401 Unauthorized ("Invalid or expired API key") using the key in `~/.openclaw/secrets/memu_api_key`. Legacy `POST /api/v1/memu/store/search` still returns 404 Not Found. Overnight 00:40 ET probe saw 503.
**Root cause:** `MEMU_API_KEY` in secrets store is expired or invalid. Legacy route compatibility remains absent.
**Fix:** Create high-priority ticket for Lenny to rotate/update the key and restore the legacy route shim.
**Prevention:** Implement proactive key health monitoring and automated rotation if possible. Add key status to the 4h rotation sweep.

_Add new failures above this line. Format: Date, Agent, What/Root cause/Fix/Prevention._

### 2026-02-22 — memU Search Contract Drift + Route Unavailability (Macklemore 16:10 ET)
**Agent:** Macklemore
**What happened:** Current sweep showed `GET /api/v1/memu/health` = 200, `POST /api/v1/memu/search` = 422 (`JSON decode error`) and `POST /api/v1/memu/store/search` = 404. Additional probes observed `/api/openapi.json` and `/api/v1/memu/recent` intermittently returning 500 responses that wrap a `429: Rate limit exceeded` condition.
**Root cause:** Auth appears accepted, but contract handling differs from prior assumptions and legacy `store/search` remains absent/unsupported while rate-limit failures are being wrapped as 5xx.
**Fix:** Escalate with concrete evidence to Lenny for schema compatibility remediation and rate-limit/error-shape stabilization (429 should not be mapped to 500).
**Prevention:** Add production contract+error-shape tests for memU endpoints and enforce explicit compatibility behavior for legacy `/store/search`/raw-`query` clients.

### 2026-02-19 — memU search still requires query_embedding, legacy store/search still 404 (Macklemore sweep)
**Agent:** Macklemore
**What happened:** Health endpoint OK (200, 0.35s). `POST /api/v1/memu/search` returns 422 requiring `query_embedding` field — free-text `query` param alone is rejected. `POST /api/v1/memu/store/search` returns 404 (legacy route never restored). No new 5xx observed.
**Root cause:** API contract still expects embedding vector, not raw text. Legacy compatibility shim was never deployed.
**Fix needed:** Either (a) add server-side embedding generation from `query` text, or (b) update all clients to send `query_embedding`. Legacy `/store/search` route should be added or formally deprecated.
**Prevention:** Pin API contract in OpenAPI spec; smoke tests should match actual contract.

### 2026-02-18 — memU API route + key drift regression (Macklemore sweep)
**Agent:** Macklemore
**What happened:** During 4h memU sweep, `/api/v1/memu/health` returned 422 (missing X-API-Key) and 401 with dummy key; `/api/v1/memu/search` returned 401 with dummy key; `/api/v1/memu/store/search` returned 404; `/api/v1/memu/search-text` returned 401 with dummy key. OpenAPI for production currently lists only `/api/v1/memu/search` and `/api/v1/memu/search-text` (no `/store/search`), indicating a potential route/API contract mismatch.
**Root cause:** Active memU key unresolved/degraded (`MEMU_API_KEY` mismatch/missing secret propagation) and stale contract assumptions in check commands.
**Fix:** Route check and failure evidence logged; create lenny ticket to confirm intended contract and, if necessary, align smoke probe/checklist with canonical endpoints or add compatibility shim.
**Prevention:** Keep smoke checklist keyed to current OpenAPI, pin endpoint contracts, and enforce key availability checks from a single shared secret source.

### 2026-02-18 — Self-Heal Cron Job Timeout
**Agent:** Lenny
**What happened:** The "Self-Heal: Restart gateway" cron job failed with consecutive timeouts (errors=2).
**Root cause:** The job meant to fix stuck processes is itself stuck/timing out.
**Fix:** Manual gateway restart triggered by Lenny.
**Prevention:** Review self-heal job timeout settings or logic.

### 2026-02-19 — Rate Limit + Mount Failure Outage
**Agent:** Lenny
**What happened:** System went dark for ~12 hours. Edrive unmounted, causing status/reporting jobs to fail. Simultaneously hit heavy rate limits on all models.
**Root cause:** Windows host rebooted or network glitch dropped the SMB mount. Rate limits likely due to retry storms from broken jobs.
**Fix:** Remounted Edrive (manual sudo mount).
**Prevention:** Add a cron job *on the host* to monitor mount health and remount automatically, or add a `check_mount` step to my standup that fails fast instead of retrying endlessly.

## 2026-02-20 08:01:12 EST — Cron auto-disabled (anti-error-budget)
- job_id: `bf42b460-2c0f-431d-b892-897eb8e6a29d`
- name: Trading Tool Pressure Test (2hr rotation)
- lastError: cron announce delivery failed
- [Fri Feb 27 18:46:55 EST 2026] ⚠️ CRITICAL: 86+ rate limit errors detected. Consider switching default model.

### 2026-06-19 → 2026-08-08 — Silent 40-day Cron Failure (lenny-daily-audit)
**Agent:** Lenny
**What happened:** The daily-audit cron failed 48 consecutive runs (HTTP 402 "unable to verify your membership") starting 2026-06-19. It was discovered only 08-08 during a manual check-in — weeks of QA/health coverage silently lost under a 2.2KB identical error stub.
**Root cause:** Pinned to `kimi-coding`/`kimi-k2.6` whose membership expired; the runtime recorded the error but nothing alerted, and identical error stubs were treated as "output exists" instead of "output failed."
**Fix:** Pinned the job to OpenRouter/`z-ai/glm-5.2` (verified 08-08); manual run + scheduled run now succeed and produce a real report.
**Prevention:** Provider preflight (fail loudly on 401/402/429 before scheduled work, never silent no-op) + cron freshness/SLA check comparing last-success age to cadence. Log in LENNY-OPERATING-PLAN.md Tier 0.

### 2026-05-13 → 2026-08-08 — 3-Month-Stale Billing Monitor hid live revenue
**Agent:** Lenny
**What happened:** `billing-monitor/latest.json` last written 2026-05-13; dashboards/alerts read it and reported $0 revenue / 0 subs for ~3 months — while Stripe actually showed a live $79/mo recurring subscription with Jun 28 + Jul 28 renewals.
**Root cause:** The monitor cron stopped running (or its writer); consumers trusted file *existence* as current, ignoring age.
**Fix:** Re-ran `monitor-billing-conversion.ts`, pulled live Stripe data, surfaced real $79/mo recurring revenue.
**Prevention:** Monitor-freshness check — `latest.json` older than declared cadence must show `STALE`/`stale_critical`, never pass as current; block revenue conclusions on stale data.

### 2026-08-08 — Live-LLM Gateway Pairing Failure (weekly test) — RESOLVED
**Agent:** Macklemore
**What happened:** Weekly live-LLM test fails at `gateway pairing required` (`client.ts:397`); gateway client is not paired on this host.
**Root cause:** Missing local gateway pairing state for the live test profile.
**Fix:** Pending — restore/pair the test gateway, or add a pairing precheck so the weekly cron fails only on product regressions, not missing local state.
**Prevention:** Verification precheck in weekly live test; treat as reliability incident (BACKLOG release-risk queue).

### 2026-08-08 — Winnie Ollama Endpoint Unreachable — RESOLVED (endpoint UP; model-list mismatch)
**Agent:** Macklemore
**What happened:** Weekly live-LLM test reports Tailscale `100.99.101.117:11434` unreachable; local-model routing (Cascade-2, Qwen3) may be unavailable.
**Root cause:** Pending investigation — cold-start >30s timeout or endpoint down.
**Fix:** Pending — verify host up, pre-warm model, or raise test timeout.
**Prevention:** Add Ollama reachability to Hub health probe (60s mesh health); flag before routing bulk work to local models.
