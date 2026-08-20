# FLEET-FEDERATION.md — Cross-Host Federation Charter
**Scope:** Protelynx 4-host fleet (Hub/Lenny, Rosie, Winnie, Airy)
**Author:** Lenny · **Drafted:** 2026-08-08
**Purpose:** Stop cross-host collisions, standardize credentials, and make every machine's agent work auditable from any other machine in the fleet.

---

## 1. Fleet Roster (live session check-in 2026-08-08)

| Host alias | Machine | SSH from Hub | SSH hop | Primary work (this snapshot) |
|---|---|---|---|---|
| **Hub / Lenny** | Mac mini `100.66.54.22` | — | — | Hermes agent (this box), NATS hub, Stripe/billing monitoring |
| **Rosie** | Harrison's Mac mini `100.72.176.67` | `ssh rosie` (key `id_mack_to_rosie`) | direct | BidCraft PR reviews (#3023/3028/3033/3036), email-CRM sync, OpenClaw gateway + memu, offline-embedding worker |
| **Winnie** | Windows `100.99.101.117` | `ssh winnie` (key `id_mack_to_winnie`) | direct | Claude Code task board: buzz (CI/estimation #3041), construct-pro (equipment, openrouter api-key), hermes bg |
| **Airy** | MacBook Air `100.91.204.10` | **direct** `ssh airy` (key added 2026-08-08) | via Winnie as fallback (`ssh winnie` → `ssh airy`) | Claude Desktop on construct-pro `feat/service-principal-actor`; Codex Desktop on `~/Documents/BuildBid` (local ownership audit, subagent "Confucius the 2nd") |

**Reachability rule:** Airy is now **directly reachable** from the Hub (`ssh airy`, user `michaelfethe`, key added 2026-08-08). The Winnie-hop (`ssh winnie` → `ssh airy`, identity `id_ed25519`) remains as a fallback if a fresh Hub key is not yet on Airy.

---

## 2. Single Source of Truth (SSOT) for coordination

These cross-host shared files are the coordination contract. **Every agent on every host reads their local copy and treats it as authoritative:**

| File | Purpose | Canonical home |
|---|---|---|
| `FLEET-FEDERATION.md` | **This charter** — fleet map, PR claim registry, credential standard, session ledger | Hub: `openclaw-shared/workspace/` |
| `BACKLOG.md` | Priorities + ownership (per-host | `Status: <agent>.json` | Live per-agent status | per-host |
| `AGENTS.md` | Operating instructions per workspace | per-host |

**Rule:** When you claim work, update your local `BACKLOG.md` + `status/<agent>.json` in the same commit/session. Sync to the Hub mirror if reachable. Never silently claim.

---

## 3. PR CLAIM REGISTRY (anti-collision)

**The problem found 2026-08-08:** BidCraft is being worked by **Rosie** (PR reviews) **and Winnie** (bidcraft worktrees) and **Airy** (BuildBid/Documents) from three boxes with no shared owner ledger. Two machines can review/commit the same PR.

**Rule — claim before you touch:**
1. Every PR/repo task gets exactly **one owning host**.
2. Claim format posted to `FLEET-FEDERATION.md` § 4 (this registry) **before starting**:
   ```
   CLAIM <pr#> <repo> <host> <branch> <agent> <utc-timestamp>
   ```
3. A PR already claimed by another host = **read-only** for you. You may review, but you may NOT open/commit/merge it.
4. Release claim with `CLAIM DONE <pr#>` or `CLAIM ABANDON <pr#> <host> <reason>`.
5. If you see your repo dirty with another host's branch, **stop and reconcile** — never force-push or reset over it.

### Live claims / observed work (2026-08-08 snapshot)
| PR / task | Repo | Host | Branch | Agent |
|---|---|---|---|---|
| #3023, #3028, #3033, #3036 reviews | bidcraft | **Rosie** | `rosie/fix-local-embedding-drift` | claude-code |
| rule-based estimation system #3041 | buzz | **Winnie** | — | claude-code |
| openrouter api-key config (2 PRs) | construct-pro | **Winnie** | — | claude-code |
| service-principal-actor | construct-pro | **Airy** | `feat/service-principal-actor` | claude-desktop |
| local ownership audit | BuildBid (`~/Documents/BuildBid`) | **Airy** | — | codex-desktop ("Confucius the 2nd") |

**NEW RESOLUTION DRIVE (2026-08-20, claimed by Hub/Lenny, dispatched to Claude CLI on Airy):**
- CLAIM #147 construct-pro Airy `feat/service-principal-actor` lenny 2026-08-20 → rebase+gate+merge
- CLAIM #68  construct-pro Airy `codex/product-entitlements-foundation` lenny 2026-08-20
- CLAIM #65  construct-pro Airy `codex/reenable-estimating-writes` lenny 2026-08-20
- CLAIM eval  construct-pro Airy (CI eval:competitive wiring branch) lenny 2026-08-20
- CLAIM demo  construct-pro Airy (WF-02/03/04 + truthful seed) lenny 2026-08-20
- CLAIM rot   construct-pro Airy (UI_BUILD_GOAL + BLD-02 #288 + loop reconcile) lenny 2026-08-20
- CLAIM triage construct-pro Airy (dirty-PR sweep #67/124/146/181/259/260/290/294/304/305) lenny 2026-08-20
| email-CRM sync (background) | bidcraft | **Rosie** | — | openclaw |

*Update this table on every claim/complete. It is the heartbeat of fleet coordination.*

---

## 4. CREDENTIAL STANDARD (the money-provider thread)

**Finding:** The same theme hit every box this check-in — an **OpenRouter / Kimi** provider issue:
- On **Hub/Lenny**: the daily-audit cron failed 40+ days on HTTP 402 `unable to verify your membership` from `kimi-k2.6`. Fixed by pinning cron to `openrouter` / `z-ai/glm-5.2`.
- On **Winnie**: "openrouter env setup" + "openrouter api key configuration (2 PRs)" in buzz AND construct-pro (8h old at check-in).
- On **Airy**: Codex + Claude both driving provider routing.

**Standard:**
1. **One credential map** lives at `FLEET-FEDERATION.md § 5` (key names + which env var + which host needs it). No host hardcodes a provider key that another host already owns.
2. **Provider of record = OpenRouter** (`OPENROUTER_API_KEY`) for cross-host agent work. Kimi/others are experimental; if a Kimi/`kimi-coding` job returns HTTP 402, **re-pin to OpenRouter immediately** — don't let membership expiry silently kill scheduled work.
3. All keys live in per-host secrets (`.env` / `.openclaw/secrets/`), **never committed**.
4. Future creds audit: one doc, four columns (`host · key · role · expiry-check`).

---

## 5. Credential map
| Key | Role | Hub/Lenny | Rosie | Winnie | Airy |
|---|---|---|---|---|---|
| `OPENROUTER_API_KEY` | Primary agent provider | ✅ | ✅ | ✅ | ✅ |
| `KIMI_API_KEY` / `KIMI_CN_API_KEY` | Experimental (returns 402 — verify) | ✅ | ✅ | — | — |
| `STRIPE_RESTRICTED_KEY` | Billing monitor (live) | ✅ | — | — | — |
| `RESEND_API_KEY` | Email alerts | ✅ | ✅ | — | — |
| SSH `id_mack_to_rosie` / `id_mack_to_winnie` | Hub→Rosie/Winnie | ✅ | ✅ | ✅ | — |
| Airy reachability | — | ❌ | ❌ | ✅ (via `id_ed25519`) | — |

*Verify entries against each host before relying on them. Update on change.*

---

## 6. Session ledger (what to audit next)
To make any host's work auditable from any other, each host should expose:
- **Claude Code:** `<host>:~/.claude/projects/<proj>/*.jsonl` (grep `lastPrompt`) · psmux sessions on winnie (`tmux list-sessions`: `monitor`, `work`, `scratch`, `ssh`).
- **Codex:** airy `~/.codex/sessions/YYYY/MM/DD/rollout-*.jsonl`.
- **OpenClaw:** rosie `~/.openclaw/workspace/shared-state.json`, `TODO.md`, `logs/`.
- **Billing/revenue:** Hub `bidcraft/reports/billing-monitor/latest.json` (⚠️ was stale 3 months — rerun `monitor-billing-conversion.ts`).

---

## 7. Immediate reconciliation actions (proposed)
1. ✅ Hub→Airy SSH key added 2026-08-08 — Airy now direct from Hub; Winnie-hop retained as fallback (§ 1).
2. Sync this charter into each host's `AGENTS.md` (drop-in § 3 + § 4) — Hub, Rosie `~/.openclaw/workspace/`, Airy `projects/bidcraft/`, winnie worktrees.
3. Reset/refresh `billing-monitor/latest.json` once the source monitor is rerun.
4. Verify `OPENROUTER_API_KEY` validity on all four hosts (single audit query) to retire the recurring 402 class of failure.