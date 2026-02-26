# Open-Source Improvement Sweep — 2026-02-24

## Addendum (6:03 PM ET)
Fresh findings from web_search/web_fetch run today focused on OpenClaw/NanoClaw/mem0/JetStream/reliability.

### 1) Findings (community + maintainer)
- **OpenClaw context integrity is a top reliability gap** — multiple fresh issues show context still overflows in tool-heavy loops and compaction logic can fail late or incompletely:
  - `openclaw/openclaw#9140` — unbounded tool outputs enter context and overflow prompts; suggested max tool output caps + truncation warning.
  - `openclaw/openclaw#3479` — compaction summaries often degrade to fallback text, causing useful history loss.
  - `openclaw/openclaw#24800` — proactive compaction is not triggered during tool loops; overflow happens before cleanup can run.
  - `openclaw/openclaw#11224` — Discord sessions bypass compaction limits and hit token blowups repeatedly.
  - Sources: https://github.com/openclaw/openclaw/issues/9140, https://github.com/openclaw/openclaw/issues/3479, https://github.com/openclaw/openclaw/issues/24800, https://github.com/openclaw/openclaw/issues/11224
- **Tool-call transport reliability for local models remains broken in practice**:
  - `openclaw/openclaw#5769` reports Ollama/OpenAI-compat provider tool calling fails when `stream: true`; local model tool execution effectively broken unless streaming disabled when tools are present.
  - Source: https://github.com/openclaw/openclaw/issues/5769
- **Agent memory partitioning is still a real multi-agent hazard**:
  - `mem0ai/mem0#3998` documents shared `userId` causing memory bleed across agents (Agent A sees Agent B context).
  - Source: https://github.com/mem0ai/mem0/issues/3998
- **NanoClaw pattern remains a high-signal alternative for isolation**:
  - NanoClaw positions itself as a small, containerized alternative with per-group filesystem isolation and isolated CLAUDE.md memory, matching OpenClaw concerns around trust and bloat.
  - Source: https://github.com/qwibitai/nanoclaw
- **JetStream docs confirm useful reliability primitives already available**:
  - Durable + pull consumer + ack/redelivery controls + message dedup via `Nats-Msg-Id` can bound at-least-once semantics and reduce loss/duplication under retry.
  - Sources: https://docs.nats.io/nats-concepts/jetstream, https://docs.nats.io/nats-concepts/jetstream/consumers, https://docs.nats.io/using-nats/developer/develop_jetstream/model_deep_dive

### 2) Idea Evaluation (Impact / Risk / Reversibility / Gain / Fit)
| Idea | Impact | Risk | Reversible? | Expected Gain | Fit w/ OpenClaw stack |
|---|---|---|---|---|---|
| **Introduce proactive context budgeting before tool-call iterations** (`contextUsed > contextWindow - reserveTokensFloor` + max single-tool output cap) | High | Low | Yes (feature flag + fallback) | Prevents hard failures and long-stuck sessions | Strong (run loop + compaction pipeline) |
| **Add provider/model-aware streaming toggle** (`tools` present => force non-streaming for Ollama/local compat) | High | Low-Med | Yes (per-model config + default false) | Restores tool calling for local/Ollama stacks | Strong (provider config path) |
| **Per-agent memory namespace isolation in mem0 plugin + namespace keys in OpenClaw prompts** | High | Low | Yes (toggle + migration-safe dual read) | Eliminates cross-agent memory bleed/confusion | Strong (agent/multi-workspace use-case) |
| **Harden outbound reliability with JetStream durable pull consumers + dedupe IDs for internal event fanout** | Med-High | Med | Yes (scoped rollout per stream/topic) | Fewer replays/lost events in retries & restarts | Medium (requires bus wiring review) |
| **NanoClaw-style containerized risky-tool execution** | Med | Med | Yes (pilot for subset of agents/tools only) | Reduces blast radius of untrusted tool actions | Medium-Strong (good fit for high-risk tool paths) |

### 3) Idea Fusion (reversible experiment)
**Fusion:** _JetStream Reliability Rail + Mem0 Isolation + NanoClaw Canary Sandbox_

Run a 7-day reversible pilot that combines:
1. _JetStream hardening_ on internal agent-event stream: durable pull consumer, ack/retry + dedupe IDs.
2. _Mem0 per-agent isolation_: route memory reads/writes using `agentId` namespace keys.
3. _NanoClaw canary sandbox_ for destructive commands: route only `admin/run`, `cleanup`, and `file/delete*` tool calls through a NanoClaw-isolated micro-worker, while other tools stay on OpenClaw.

**Experiment design (reversible):**
- _Scope_: 1 production-like non-user-critical lane.
- _Duration_: 7 days / fixed 5 tools.
- _Success metrics_: context overflow incidents, session reset rate, tool-call success rate, cross-agent memory false-positives, and destructive-command containment events.
- _Rollback_: feature flags + queue override returning all calls to default OpenClaw paths.

### 4) Top recommended actions for backlog
- **P0:** Add proactive compaction guardrails (context precheck + tool output hard cap) to prevent irrecoverable context overflow.
- **P1:** Add auto non-streaming fallback for provider/tooling when stream mode breaks tool-calling.
- **P2:** Enforce per-agent memory partitioning in mem0 plugin paths; avoid memory bleed across agent IDs.

## Addendum (11:39 PM ET)
Fresh findings from this sweep (web_search + web_fetch across OpenClaw/NanoClaw/JetStream/reliability channels).

### 1) New findings (deduped by title/URL)
- **OpenClaw issue #14729**: deterministic validation failures can get stuck in infinite retry loops (`read({})` repeated) until context exhaustion; suggests non-retryable tags + identical-failure breaker + per-turn failure cap.
  - Source: https://github.com/openclaw/openclaw/issues/14729
- **OpenClaw issue #14064**: model can produce “empty response after max tokens” + silent truncation behavior; suggests compaction recovery path should be invoked during loops rather than after completion.
  - Source: https://github.com/openclaw/openclaw/issues/14064
- **OpenClaw issue #7526**: Telegram long-polling channel dies ~8 minutes without reconnect despite plugin status okay; adding retry/backoff restored >23h uptime.
  - Source: https://github.com/openclaw/openclaw/issues/7526
- **NanoClaw community design signal**: containerized per-group execution and “skills over features” is a direct mitigation path for OS blast-radius and bloat fatigue for single-user setups.
  - Source: https://github.com/qwibitai/nanoclaw , https://github.com/qwibitai/nanoclaw/issues/31
- **JetStream reliability primitives**: durable consumers + dead-letter-like handling + message deduplication are standard patterns for reliable fan-out/retry without unbounded duplicate work.
  - Source: https://docs.nats.io/using-nats/developer/develop_jetstream/consumers , https://docs.nats.io/using-nats/developer/develop_jetstream/model_deep_dive , https://docs.nats.io/using-nats/developer/develop_jetstream/acknowledgements

### 2) Idea evaluation (short)
1. **Validation-failure breaker + deterministic loop cap** — Impact: high (prevents runaway loops), risk: low, reversible: yes, gain: immediate stability, fit: high (tool-execution path).
2. **Overflow recovery as explicit state machine** (overflow/empty-completion detection during tool loops) — Impact: high, risk: medium-low, reversible: yes, gain: fewer dead sessions, fit: high.
3. **Long-poll reconnect defaults** (Telegram/long-lived channels) — Impact: medium-high, risk: low, reversible: yes, gain: lower manual restarts, fit: high (plugin/runtime health).
4. **JetStream DLQ + dedupe IDs for internal queues** — Impact: medium-high, risk: medium, reversible: yes, gain: cleaner replay semantics, fit: medium-high.
5. **Optional NanoClaw-style canary sandbox for destructive tool families** — Impact: medium, risk: medium (routing complexity), reversible: yes, gain: lower security blast radius, fit: medium-high for high-risk workloads.

### 3) Fusion proposal (reversible experiment)
**Fusion: “Reliability Rail + Isolation Rail”**
- Combine 1) validation failure breaker + 2) queue dead-letter retry path + 3) NanoClaw-style canary worker.
- 5-day experiment on one non-critical lane, 3 risky tools (`file/delete`, `exec`, `admin/run`) only.
- **Controls:** feature flags and shadow logging; on-call fallback to single-path OpenClaw in 1 click.
- **Pass/fail:** zero infinite-loop incidents, zero unrecoverable empty-loop sessions, zero destructive-command escape outside canary, duplicate delivery rate <3%.

### 4) Backlog-ready priority updates (P0/P1/P2)
- **P0:** Add deterministic non-retryable classification + identical failure breaker for tool calls.
- **P1:** Add overflow-recovery branch for empty/silent completion states during active tool loops.
- **P2:** Turn on bounded reconnect policy for Telegram long-poll plus JetStream dedupe/DLQ path for internal event queue.  
