# S1 Security Audit — mission-control + x-twitter
Date: 2026-02-28
Auditor: Lenny (QA/Security lane)

---

## mission-control

**Location:** `~/openclaw-shared/workspace/skills/mission-control/`
(Note: `/opt/homebrew/lib/node_modules/openclaw/skills/mission-control/` does NOT exist — skill lives in shared workspace only.)

### Files reviewed:

| File | MD5 |
|------|-----|
| `scripts/sync-to-opensource.sh` | `6c326f8a321a669bb4776cca2e0d07c0` |
| `scripts/update-version.sh` | `f81292d67cf1a99e4bddf4c5e2ad865d` |
| `scripts/mc-update.sh` | `ac8da97bfa76c5e42bf94d7c45492761` |
| `assets/transforms/github-mission-control.mjs` | `a2e66ab38b64fc17eb04603bd8b10658` |

### Analysis:

**`sync-to-opensource.sh`** — Writes a static sanitized JSON example to local `assets/data/crons-example.json`. No env reads, no network calls. ✅ CLEAN

**`update-version.sh`** — Runs `git log` for a build hash, writes `assets/data/version.json` locally. No credentials read, no network calls. ✅ CLEAN

**`mc-update.sh`** — Reads/writes local `tasks.json` via embedded Python. Passes task metadata via env vars (MC_TASK_ID, MC_NEW_STATUS, etc. — NOT credential data). Does `git add / commit / push` at end if file changed — standard git push to whatever the repo remote is. No secrets read. No external exfiltration beyond normal git push. ✅ CLEAN

**`github-mission-control.mjs`** (webhook transform — most complex file):
- **Reads** `~/.clawdbot/secrets/github-webhook-secret` → used ONLY locally for HMAC validation of incoming GitHub webhooks. Never sent externally. ✅
- **Reads** `~/.config/gh/hosts.yml` to extract GitHub OAuth token → sent ONLY to `api.github.com` for fetching tasks.json content. Expected behavior for a GitHub webhook handler. ✅
- **Reads** `SLACK_BOT_TOKEN` from env/config → sent ONLY to `slack.com/api/chat.postMessage`. Expected Slack API usage. ✅
- **Reads** `CLAWDBOT_HOOK_TOKEN` from env → sent ONLY to local gateway `http://127.0.0.1:18789`. Local only. ✅
- **External hosts contacted:** `api.github.com`, `slack.com` — both are expected, declared in skill purpose.
- **No reads of** `~/.openclaw/secrets/` or other credential stores beyond the declared webhook secret.
- **No unexpected disk writes** — writes only to `data/tasks.json` and `data/.tasks-snapshot.json` and `data/.webhook-debug.log` within the configured workspace path.

### Findings: CLEAN

No credential harvesting detected. No exfiltration to unexpected hosts. Credential reads are scoped to expected services (GitHub, Slack, local gateway). HMAC secret is used locally only.

---

## x-twitter

**Location:** `~/openclaw-shared/workspace/skills/x-twitter/`
(Note: `~/.openclaw/skills/` contains no x-twitter/twitter-related skill — only `antfarm-workflows` and `firecrawl` found there.)

### Files reviewed:

| File | MD5 |
|------|-----|
| `bin/twclaw.js` | `ac86cfbc97eff76679c2681516594a53` |
| `bin/twclaw-real.js` | `d48f95766fe2d2bc132082cebbf19bdf` |

### Analysis:

**`twclaw.js`** (mock CLI) — Reads `TWITTER_BEARER_TOKEN`, `TWITTER_API_KEY` from env for `auth-check` command only, prints first 8 chars of bearer token to stdout (standard auth-check UX, not exfiltration). Makes **zero network calls** — all data is hardcoded mock data. ✅ CLEAN

**`twclaw-real.js`** (real posting CLI) — Reads OAuth 1.0a credentials from env: `TWITTER_API_KEY`, `TWITTER_API_SECRET`, `TWITTER_ACCESS_TOKEN`, `TWITTER_ACCESS_TOKEN_SECRET`, `TWITTER_BEARER_TOKEN`. Makes HTTPS calls **exclusively to `api.twitter.com`** — the declared/expected endpoint. No third-party relay, no logging of secrets, no unexpected writes. Standard OAuth 1.0a HMAC-SHA1 signing. ✅ CLEAN

### Findings: CLEAN

Credentials read from env (expected pattern for Twitter/X API clients). All network traffic goes exclusively to `api.twitter.com`. No exfiltration, no credential logging, no unexpected disk writes.

---

## ~/.openclaw/skills/ scan

Skills found: `antfarm-workflows`, `firecrawl`
No x-twitter or mission-control skill present. No audit required for this location.

---

## Verdict: ✅ SAFE

Both skills are clean. No credential harvesting, no exfiltration to unexpected hosts, no reads of `~/.openclaw/secrets/` or similar credential stores sent externally. All external calls are to declared, expected services (api.github.com, slack.com, api.twitter.com, local gateway 127.0.0.1).

**Notable observation:** `github-mission-control.mjs` does read `~/.config/gh/hosts.yml` (gh CLI config containing GitHub OAuth token) — this is expected for a GitHub webhook transformer but worth monitoring if the skill is ever updated.
