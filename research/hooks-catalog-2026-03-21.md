# OpenClaw Hooks Catalog — Quality, Persistence, Efficiency, Reliability
*Research date: 2026-03-21 | Subagent: research-quality-hooks*

---

## Current Hook State

```
4/4 hooks ready (all bundled)
- 🚀 boot-md         gateway:startup → runs BOOT.md
- 📎 bootstrap-extra-files  → inject workspace files
- 📝 command-logger  command → audit log to ~/.openclaw/logs/commands.log
- 💾 session-memory  command:new, command:reset → save context to memory/
```

No custom hooks directory exists yet (`~/.openclaw/hooks/` is absent).

---

## Hook System Architecture

### Two Mechanisms

**1. Internal Hooks** (simpler — HOOK.md + handler.ts)
- Auto-discovered from `~/.openclaw/hooks/<name>/HOOK.md` + `handler.ts`
- Events: `command`, `command:new`, `command:reset`, `agent:bootstrap`, `gateway:startup`, `message:received`, `message:sent`, `message:preprocessed`
- Handler signature: `async (event: InternalHookEvent) => void`
- Config: `hooks.internal.entries.<name>.enabled: true/false`

**2. Plugin Hooks** (more powerful — full plugin via `api.on()`)
- Events: `before_compaction`, `after_compaction`, `tool_result_persist`, `llm_output`, `llm_input`, `before_tool_call`, `after_tool_call`, `message_sending`, `before_message_write`, `session_start`, `session_end`, `gateway_start`
- Can **mutate** events (modify tool results, cancel messages, override model)
- Require a full plugin package with `index.ts`

### Available Plugin Hook Events (confirmed from types.d.ts)
```
before_model_resolve   → override model/provider per-run
before_prompt_build    → inject context into system prompt
before_agent_start     → modify prompt + model at start
llm_input              → observe full LLM input (model, prompt, history)
llm_output             → observe output + token usage (input/output/cacheRead/total)
agent_end              → observe completion (success, durationMs)
before_compaction      → observe before compaction (messageCount, tokenCount, sessionFile)
after_compaction       → observe after (compactedCount, sessionFile)
before_reset           → observe before reset (sessionFile, messages)
message_received       → observe received messages
message_sending        → observe/modify/CANCEL outgoing messages (return {cancel:true})
message_sent           → observe sent messages (success/failure)
before_tool_call       → observe/block/modify tool calls (return {block:true})
after_tool_call        → observe tool results (durationMs)
tool_result_persist    → MODIFY tool results before transcript write
before_message_write   → block/modify messages before write
session_start/end      → session lifecycle
subagent_spawning/ended → subagent lifecycle
gateway_start/stop     → gateway lifecycle
```

---

## Hook Catalog

### Scoring Key
- **Value**: Low / Med / High (impact on known pain points)
- **Complexity**: Low / Med / High (implementation effort)
- **Value/Effort Ratio**: ★☆☆ to ★★★ (higher = build first)

---

## CATEGORY A — QUALITY HOOKS

### A1. Pre-Response Validator
- **Event**: `message_sending` (plugin hook — can cancel)
- **Description**: Scan outbound content for prompt injection markers, PII patterns, message size limit violations before delivery
- **Complexity**: Med | **Value**: Med | **Build time**: 3h
- **Ratio**: ★★☆
- **Notes**: `message_sending` can return `{cancel: true}` to suppress. Limited value since messages are agent-generated, not user-injected. Better applied at `message_received` for inbound injection detection.

### A2. Session Compaction Logger ⭐ TOP 5
- **Event**: `before_compaction` + `after_compaction` (plugin hooks)
- **Description**: Log compaction events to `~/.openclaw/logs/compaction.log` — captures messageCount, tokenCount, compactedCount, sessionFile path, timestamp. Helps track context loss over long sessions.
- **Complexity**: Low | **Value**: High | **Build time**: 1.5h
- **Ratio**: ★★★
- **Handler (before_compaction)**:
```typescript
api.on('before_compaction', async (event, ctx) => {
  const entry = {
    timestamp: new Date().toISOString(),
    phase: 'before',
    agentId: ctx.agentId,
    sessionKey: ctx.sessionKey,
    messageCount: event.messageCount,
    compactingCount: event.compactingCount,
    tokenCount: event.tokenCount,
    sessionFile: event.sessionFile,
  };
  await fs.appendFile(logPath, JSON.stringify(entry) + '\n');
});

api.on('after_compaction', async (event, ctx) => {
  const entry = {
    timestamp: new Date().toISOString(),
    phase: 'after',
    agentId: ctx.agentId,
    sessionKey: ctx.sessionKey,
    messageCount: event.messageCount,
    compactedCount: event.compactedCount,
    tokenCount: event.tokenCount,
    sessionFile: event.sessionFile,
    compressionRatio: event.compactedCount / (event.messageCount || 1),
  };
  await fs.appendFile(logPath, JSON.stringify(entry) + '\n');
});
```

### A3. Tool Result Auditor ⭐ TOP 5
- **Event**: `tool_result_persist` (plugin hook — can mutate)
- **Description**: Strip/redact API keys, tokens, and secrets from tool results before they hit the session transcript. Uses regex patterns matching known key formats.
- **Complexity**: Low | **Value**: High | **Build time**: 2h
- **Ratio**: ★★★
- **Handler pseudocode**:
```typescript
const SECRET_PATTERNS = [
  /sk-[A-Za-z0-9]{20,}/g,          // OpenAI keys
  /sk-ant-[A-Za-z0-9-]{20,}/g,     // Anthropic keys
  /AIza[A-Za-z0-9_-]{35}/g,        // Google API keys
  /Bearer\s+[A-Za-z0-9._-]{20,}/g, // Bearer tokens
  /token["\s:=]+["']?[A-Za-z0-9._-]{20,}/gi, // generic token= patterns
  /key["\s:=]+["']?[A-Za-z0-9._-]{20,}/gi,   // generic key= patterns
];

api.on('tool_result_persist', (event, ctx) => {
  const msg = event.message;
  const str = JSON.stringify(msg);
  let redacted = str;
  for (const pattern of SECRET_PATTERNS) {
    redacted = redacted.replace(pattern, '[REDACTED]');
  }
  if (redacted !== str) {
    return { message: JSON.parse(redacted) };
  }
  // return void = no change
});
```

---

## CATEGORY B — PERSISTENCE HOOKS

### B1. Status File Updater
- **Event**: `command:new`, `command:reset` (internal hook)
- **Description**: Write `status/<agent>.json` with session metadata (sessionKey, sessionId, last command, timestamp) on session boundaries. Fixes stale status file problem.
- **Complexity**: Low | **Value**: High | **Build time**: 1h
- **Ratio**: ★★★
- **Notes**: Complements existing `session-memory` hook. Needs agent ID resolution from sessionKey.

### B2. Shared-State Syncer
- **Event**: `agent:bootstrap` (internal hook) or `before_prompt_build` (plugin hook for context injection)
- **Description**: On agent bootstrap, load `shared-state.json` and inject high-value fields as prepended context. Ensures agents always have current shared state without reading the file themselves.
- **Complexity**: Med | **Value**: Med | **Build time**: 2h
- **Ratio**: ★★☆
- **Notes**: `before_prompt_build` returns `{ prependContext: "..." }` which is injected per-turn. Risk: stale if shared-state changes mid-session. Better as a one-time `agent:bootstrap` inject.

### B3. Checkpoint Writer
- **Event**: `llm_output` (plugin hook — fires after each LLM turn)
- **Description**: After each assistant turn, append a DID/NEXT/NEED-format checkpoint to `memory/YYYY-MM-DD.md`. Captures model used, turn cost estimate, session key.
- **Complexity**: Med | **Value**: Med | **Build time**: 2.5h
- **Ratio**: ★★☆
- **Notes**: High write frequency. Use debounce or only write on significant turns (not sub-agent calls). The `message_sent` internal hook is simpler but only fires on outbound channel messages.

### B4. Coordination File Watcher
- **Event**: No direct hook. Would require a filesystem watcher service or `gateway_start` to set up an `fs.watch()` on BACKLOG.md.
- **Description**: Watch BACKLOG.md for changes; trigger agent re-prioritization message.
- **Complexity**: High | **Value**: Low | **Build time**: 4h
- **Ratio**: ★☆☆
- **Notes**: OpenClaw hooks are event-driven, not polling. An `fs.watch()` in a plugin service (`registerService`) could work but adds complexity. Low ROI given BACKLOG is already read at boot via boot-md.

---

## CATEGORY C — EFFICIENCY HOOKS

### C1. Duplicate Message Detector ⭐ TOP 5
- **Event**: `message_received` (internal hook) — OR `message_sending` (plugin hook, can cancel)
- **Description**: Cache last N inbound messages with timestamps. On each received message, check if an identical/near-identical message was seen in the last 60s window. If duplicate, suppress. Uses in-memory Map (cleared on gateway restart).
- **Complexity**: Med | **Value**: High | **Build time**: 2h
- **Ratio**: ★★★
- **Handler pseudocode**:
```typescript
const recentMessages = new Map<string, number>(); // content hash → timestamp
const WINDOW_MS = 60_000;
const CLEANUP_INTERVAL = 5 * 60_000;

// Cleanup stale entries
setInterval(() => {
  const cutoff = Date.now() - WINDOW_MS;
  for (const [k, ts] of recentMessages) {
    if (ts < cutoff) recentMessages.delete(k);
  }
}, CLEANUP_INTERVAL);

// Internal hook handler (message:received)
export default async function handler(event: InternalHookEvent) {
  if (event.type !== 'message' || event.action !== 'received') return;
  const ctx = event.context as MessageReceivedHookContext;
  const key = `${ctx.channelId}:${ctx.from}:${ctx.content}`;
  const now = Date.now();
  const last = recentMessages.get(key);
  if (last && (now - last) < WINDOW_MS) {
    event.messages.push('[duplicate suppressed]'); // or just drop
    return;
  }
  recentMessages.set(key, now);
}
```

### C2. Model Cost Logger ⭐ TOP 5
- **Event**: `llm_output` (plugin hook)
- **Description**: Log model, provider, token usage (input/output/cache_read/cache_write/total), estimated cost, agentId, sessionKey to `~/.openclaw/logs/model-cost.csv`. Enables cost analysis and rate-limit debugging.
- **Complexity**: Low | **Value**: High | **Build time**: 1h
- **Ratio**: ★★★
- **Handler pseudocode**:
```typescript
// Approximate cost rates (per 1M tokens)
const COST_RATES: Record<string, {in: number, out: number}> = {
  'claude-sonnet-4-6': { in: 3, out: 15 },
  'claude-opus-4-6': { in: 15, out: 75 },
  'gpt-5.4': { in: 10, out: 30 },
  'gemini-3.1-pro-preview': { in: 1.25, out: 5 },
};

api.on('llm_output', async (event, ctx) => {
  const rates = COST_RATES[event.model] ?? { in: 5, out: 15 };
  const inputTokens = event.usage?.input ?? 0;
  const outputTokens = event.usage?.output ?? 0;
  const estimatedCost = (inputTokens * rates.in + outputTokens * rates.out) / 1_000_000;
  
  const row = [
    new Date().toISOString(),
    ctx.agentId ?? 'unknown',
    event.provider,
    event.model,
    inputTokens,
    outputTokens,
    event.usage?.cacheRead ?? 0,
    event.usage?.cacheWrite ?? 0,
    estimatedCost.toFixed(6),
    event.sessionId,
  ].join(',') + '\n';
  
  await fs.appendFile(csvPath, row);
});
```

### C3. Token Budget Tracker
- **Event**: `llm_output` (plugin hook)
- **Description**: Track cumulative token usage per sessionId. Alert via internal message when approaching configurable limits (e.g., 80k tokens = warn, 120k = alert).
- **Complexity**: Med | **Value**: Med | **Build time**: 2h
- **Ratio**: ★★☆
- **Notes**: Can be combined with Model Cost Logger (same event, same plugin).

### C4. Cron NOOP Detector
- **Event**: `message_sent` (internal hook)
- **Description**: For messages from cron-triggered sessions, track consecutive identical outputs. Alert when 3x identical in a row. Uses a rolling hash per `trigger=cron` sessions.
- **Complexity**: Med | **Value**: Med | **Build time**: 3h
- **Ratio**: ★★☆
- **Notes**: `trigger` field available in `PluginHookAgentContext` (agent hooks). Filter by `ctx.trigger === 'cron'`. Persist state to a JSON file (not in-memory) to survive restarts.

---

## CATEGORY D — RELIABILITY HOOKS

### D1. Health Probe Hook
- **Event**: `gateway_start` (plugin hook)
- **Description**: On gateway startup, async-ping memU (`/health`), Railway API, and key services. Log results to `~/.openclaw/logs/health-probes.log`. Non-blocking (fire-and-forget).
- **Complexity**: Low | **Value**: High | **Build time**: 1.5h
- **Ratio**: ★★★

### D2. Edrive Mount Watcher ⭐ TOP 5
- **Event**: `agent:bootstrap` (internal hook) OR `gateway_start` (plugin hook)
- **Description**: On agent bootstrap, check if `/Volumes/Edrive` (and `/Volumes/EDrive-1`) exists. Log mount state to `~/.openclaw/logs/edrive-mount.log`. If unmounted, write a degraded-mode flag that other agents can check.
- **Complexity**: Low | **Value**: High | **Build time**: 1h
- **Ratio**: ★★★
- **Handler pseudocode**:
```typescript
import fs from 'node:fs/promises';
import path from 'node:path';

export default async function handler(event: InternalHookEvent) {
  if (event.type !== 'agent' || event.action !== 'bootstrap') return;
  
  const driveChecks = [
    '/Volumes/EDrive-1/Projects/agent-coordination',
    '/Volumes/Edrive/Projects/agent-coordination',
    '/Users/mfethe/agent_coordination',
  ];
  
  const results: Record<string, boolean> = {};
  for (const p of driveChecks) {
    try {
      await fs.access(p);
      results[p] = true;
    } catch {
      results[p] = false;
    }
  }
  
  const logLine = JSON.stringify({
    timestamp: new Date().toISOString(),
    sessionKey: event.sessionKey,
    agentId: (event.context as any).agentId,
    mounts: results,
    degraded: !Object.values(results).some(Boolean),
  }) + '\n';
  
  const logDir = path.join(process.env.HOME!, '.openclaw', 'logs');
  await fs.mkdir(logDir, { recursive: true });
  await fs.appendFile(path.join(logDir, 'edrive-mount.log'), logLine);
  
  // Write degraded flag for other hooks to read
  const flagPath = path.join(logDir, 'edrive-degraded.flag');
  if (!Object.values(results).some(Boolean)) {
    await fs.writeFile(flagPath, new Date().toISOString());
  } else {
    await fs.rm(flagPath, { force: true });
  }
}
```

### D3. Secret Exposure Scanner (Outbound)
- **Event**: `message_sending` (plugin hook — can cancel/modify)
- **Description**: Scan ALL outbound messages for patterns matching API keys, tokens, passwords before delivery. Redact or block delivery. Similar patterns to Tool Result Auditor but for the channel delivery layer.
- **Complexity**: Low | **Value**: High | **Build time**: 1.5h
- **Ratio**: ★★★
- **Notes**: `message_sending` returns `{ content: redactedContent }` to replace, or `{ cancel: true }` to block. Use same regex patterns as A3.

---

## Priority Ranking (Value/Effort Ratio)

| Rank | Hook | Category | Complexity | Value | Est. Hours | Ratio |
|------|------|----------|------------|-------|------------|-------|
| 1 | Edrive Mount Watcher | Reliability | Low | High | 1h | ★★★ |
| 2 | Model Cost Logger | Efficiency | Low | High | 1h | ★★★ |
| 3 | Tool Result Auditor | Quality | Low | High | 2h | ★★★ |
| 4 | Session Compaction Logger | Quality | Low | High | 1.5h | ★★★ |
| 5 | Duplicate Message Detector | Efficiency | Med | High | 2h | ★★★ |
| 6 | Status File Updater | Persistence | Low | High | 1h | ★★★ |
| 7 | Secret Exposure Scanner | Reliability | Low | High | 1.5h | ★★★ |
| 8 | Health Probe Hook | Reliability | Low | High | 1.5h | ★★★ |
| 9 | Token Budget Tracker | Efficiency | Med | Med | 2h | ★★☆ |
| 10 | Cron NOOP Detector | Efficiency | Med | Med | 3h | ★★☆ |
| 11 | Shared-State Syncer | Persistence | Med | Med | 2h | ★★☆ |
| 12 | Checkpoint Writer | Persistence | Med | Med | 2.5h | ★★☆ |
| 13 | Pre-Response Validator | Quality | Med | Med | 3h | ★★☆ |
| 14 | Coordination File Watcher | Persistence | High | Low | 4h | ★☆☆ |

**Total estimated build time for top 8: ~12h**
**Top 5 alone: ~8.5h**

---

## Recommended Implementation Order

### Phase 1 — Observability (quick wins, low risk, ~4h)
1. **Edrive Mount Watcher** — internal hook on `agent:bootstrap`, simple fs.access checks
2. **Model Cost Logger** — plugin hook on `llm_output`, CSV append, zero risk
3. **Session Compaction Logger** — plugin hook on `before_compaction`/`after_compaction`

### Phase 2 — Security (medium effort, high protection, ~3.5h)
4. **Tool Result Auditor** — plugin hook on `tool_result_persist`, mutates messages
5. **Secret Exposure Scanner** — plugin hook on `message_sending`, can cancel/modify

### Phase 3 — Reliability (fixes known pain points, ~3h)
6. **Duplicate Message Detector** — internal hook on `message:received`, in-memory dedup
7. **Status File Updater** — internal hook on `command:new`/`command:reset`
8. **Health Probe Hook** — plugin hook on `gateway_start`, async service checks

---

## Implementation Notes

### Internal Hook Structure (`~/.openclaw/hooks/<name>/`)
```
~/.openclaw/hooks/edrive-mount-watcher/
  HOOK.md     # frontmatter: name, events, description
  handler.ts  # default export: async (event) => void
```

**HOOK.md frontmatter format:**
```yaml
---
name: edrive-mount-watcher
description: "Check Edrive mount state on agent bootstrap"
metadata:
  openclaw:
    emoji: "💽"
    events: ["agent:bootstrap"]
    requires:
      config: []
---
```

### Plugin Hook Structure
For hooks using `api.on()` (compaction, llm_output, tool_result_persist, message_sending), they **must** be packaged as an OpenClaw plugin:
```
~/.openclaw/plugins/agent-quality-plugin/
  index.ts    # exports OpenClawPluginModule
  package.json
```

### Config Additions Needed

For internal hooks (auto-discovered from `~/.openclaw/hooks/`), no config needed if hooks are dropped into the directory.

For plugin hooks, add to `~/.openclaw/config.json`:
```json
{
  "plugins": {
    "entries": {
      "agent-quality-plugin": {
        "enabled": true
      }
    }
  }
}
```

### Quick Win: Model Cost + Compaction Logging in One Plugin
Combine `llm_output`, `before_compaction`, `after_compaction`, and `tool_result_persist` into a single plugin (`agent-observability-plugin`) to avoid multiple plugin registrations. Plugin hooks are all registered in one `api.on()` block — no overhead.

---

## Known Gaps / Events Not Available

| Requested | Available | Workaround |
|-----------|-----------|------------|
| `session:compact:before` | `before_compaction` ✅ (plugin only) | Use plugin hook |
| `message:preprocessed` | `message_received` (internal) or `before_prompt_build` (plugin) | Both available |
| `agent:bootstrap` context injection | `before_prompt_build` → `prependContext` | Plugin hook returns context |
| Coordination file watcher | No direct hook for fs changes | Use `registerService` with `fs.watch()` |
| Per-turn checkpoint writer | `llm_output` fires per-turn | Available, use debounce |

---

*Written by research-quality-hooks subagent. Artifacts stored in workspace/research/.*
