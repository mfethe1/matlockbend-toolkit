# NATS Communication Hooks for OpenClaw — Design Doc

**Date:** 2026-03-21  
**Author:** Research subagent (Macklemore team)  
**Status:** APPROVED FOR IMPLEMENTATION

---

## Executive Summary

NATS is **already installed and running** on this machine. The path from file-based coordination to event-driven NATS pub/sub is minimal. This doc provides a complete design for a NATS bridge hook pack that publishes OpenClaw events to NATS and enables cross-agent coordination without touching a single file.

---

## 1. Current State Assessment

### ✅ NATS is Ready

| Item | Status | Detail |
|------|--------|--------|
| `nats-server` | ✅ Running (PID 707) | `/opt/homebrew/opt/nats-server/bin/nats-server` |
| Version | v2.12.4 | Current stable |
| JetStream | ✅ Enabled | Config at `/Users/mfethe/openclaw-shared/workspace/scripts/nats.conf` |
| Port | 4222 | Standard NATS port |
| Monitor | 8222 | HTTP monitor available |
| `nats` CLI | ✅ `/opt/homebrew/bin/nats` v0.3.1 | |
| `nats` npm | ❌ Not installed | Needs `npm install nats` in hook dir |

### Existing NATS Config

```
/Users/mfethe/openclaw-shared/workspace/scripts/nats.conf
/Users/mfethe/openclaw-shared/agent-lenny-swarm-heartbeat/scripts/nats.conf
```

Current JetStream config (from lenny swarm heartbeat):
```conf
port: 4222
monitor_port: 8222

jetstream {
    store_dir: "/home/michael-fethe/.openclaw/workspace/nats-data"
    max_mem: 1G
    max_file: 10G
}
```

**Fix needed:** `store_dir` path uses `/home/` instead of `/Users/`. For macOS, update to:
```conf
store_dir: "/Users/mfethe/.openclaw/nats-data"
```

### OpenClaw Hook Events Available

From the plugin SDK type definitions, OpenClaw fires these hook events:

| Event Key | Type | Action | Context Fields |
|-----------|------|--------|----------------|
| `command` | command | any | action, sessionKey, senderId, commandSource |
| `command:new` | command | new | same |
| `command:reset` | command | reset | same |
| `message:received` | message | received | from, content, channelId, conversationId, messageId |
| `message:sent` | message | sent | to, content, success, channelId, isGroup |
| `message:transcribed` | message | transcribed | transcript, channelId, mediaPath |
| `message:preprocessed` | message | preprocessed | from, bodyForAgent, isGroup, groupId |
| `agent:bootstrap` | agent | bootstrap | workspaceDir, sessionKey, agentId |
| `gateway:startup` | gateway | startup | workspaceDir |

Hook handler signature: `async (event: InternalHookEvent) => void`  
Fire-and-forget wrapper: `fireAndForgetHook(task, label)` available from plugin SDK.

---

## 2. NATS Subject Taxonomy

### Design Principles
- Use dot-notation hierarchy for filtering
- Keep subjects short and predictable
- Use `>` wildcard for broad subscriptions, `*` for single token
- JetStream streams capture durable subjects

### Full Subject Map

```
# OpenClaw Gateway Lifecycle
openclaw.gateway.startup                  # gateway just started
openclaw.gateway.shutdown                 # gateway stopping (future)

# Session Commands (replaces watching commands.log)
openclaw.commands.>                       # all commands
openclaw.commands.new                     # /new issued
openclaw.commands.reset                   # /reset issued  
openclaw.commands.stop                    # /stop issued
openclaw.commands.{action}               # any other command

# Message Events
openclaw.messages.received                # inbound message from any channel
openclaw.messages.sent                    # outbound message sent
openclaw.messages.transcribed             # voice/audio transcribed

# Agent Lifecycle
openclaw.agents.bootstrap                 # any agent bootstrapped
openclaw.agents.{name}.bootstrap          # specific agent bootstrapped
openclaw.agents.{name}.inbox             # DIRECT INBOX for an agent
openclaw.agents.{name}.status            # agent status updates

# Team Agents (concrete)
openclaw.agents.macklemore.inbox
openclaw.agents.lenny.inbox
openclaw.agents.winnie.inbox
openclaw.agents.rosie.inbox

# Cross-agent coordination
openclaw.coordination.backlog.updated     # BACKLOG.md changed
openclaw.coordination.handoff            # explicit agent handoff
openclaw.coordination.decision_needed    # escalation requiring input
openclaw.coordination.alert              # P0 alert to all agents

# Per-channel message streams (for multi-channel setups)
openclaw.channels.telegram.received
openclaw.channels.discord.received
openclaw.channels.whatsapp.received
```

### Subscription Patterns Per Agent

| Agent | Subscribes To | Purpose |
|-------|--------------|---------|
| Macklemore | `openclaw.agents.macklemore.inbox`, `openclaw.gateway.>`, `openclaw.coordination.alert` | Direct tasks, infra events |
| Lenny | `openclaw.agents.lenny.inbox`, `openclaw.commands.>`, `openclaw.coordination.alert` | QA monitoring |
| Winnie | `openclaw.agents.winnie.inbox`, `openclaw.messages.received`, `openclaw.coordination.alert` | Product signals |
| Rosie | `openclaw.agents.rosie.inbox`, `openclaw.coordination.alert` | Analytics triggers |
| All | `openclaw.coordination.decision_needed` | Escalation broadcast |

---

## 3. JetStream Configuration for Durability

```conf
# Add to /Users/mfethe/openclaw-shared/workspace/scripts/nats.conf
port: 4222
monitor_port: 8222

jetstream {
    store_dir: "/Users/mfethe/.openclaw/nats-data"
    max_mem: 512M
    max_file: 5G
}
```

### Streams to Create

```bash
# All OpenClaw events — durable, replayed on reconnect
nats stream add OPENCLAW \
  --subjects "openclaw.>" \
  --storage file \
  --retention limits \
  --max-age 7d \
  --max-msgs 100000 \
  --discard old \
  --ack

# Per-agent inbox streams — work queue semantics (consumed once)
nats stream add AGENT_INBOXES \
  --subjects "openclaw.agents.*.inbox" \
  --storage file \
  --retention workqueue \
  --max-age 24h \
  --ack

# Commands audit stream — for Lenny's QA
nats stream add COMMANDS \
  --subjects "openclaw.commands.>" \
  --storage file \
  --retention limits \
  --max-age 30d \
  --max-msgs 50000
```

### Consumers Per Agent

```bash
# Push consumer for Macklemore inbox
nats consumer add AGENT_INBOXES macklemore-inbox \
  --filter "openclaw.agents.macklemore.inbox" \
  --deliver all \
  --ack explicit \
  --max-deliver 3 \
  --wait 30s

# Repeat for lenny-inbox, winnie-inbox, rosie-inbox
```

---

## 4. NATS Bridge Hook — Full Implementation

### Directory Structure

```
~/.openclaw/hooks/nats-bridge/
├── HOOK.md           # Hook manifest
├── handler.ts        # Main hook handler  
├── package.json      # nats npm dependency
└── nats-client.ts    # Singleton NATS connection manager
```

### HOOK.md

```markdown
---
name: nats-bridge
description: "Publish OpenClaw events to NATS for cross-agent coordination"
metadata:
  {
    "openclaw": {
      "emoji": "📡",
      "events": [
        "gateway:startup",
        "command",
        "message:received",
        "message:sent",
        "message:preprocessed",
        "agent:bootstrap"
      ],
      "requires": {
        "bins": []
      }
    }
  }
---

# NATS Bridge Hook

Publishes OpenClaw hook events to a local NATS server for real-time
cross-agent coordination. Falls back silently if NATS is unavailable.

## Setup

```bash
cd ~/.openclaw/hooks/nats-bridge
npm install
openclaw hooks enable nats-bridge
openclaw gateway restart
```
```

### package.json

```json
{
  "name": "nats-bridge-hook",
  "version": "1.0.0",
  "type": "module",
  "dependencies": {
    "nats": "^2.28.0"
  }
}
```

### nats-client.ts (Singleton Connection Manager)

```typescript
// ~/.openclaw/hooks/nats-bridge/nats-client.ts
import { connect, NatsConnection, StringCodec } from "nats";

const NATS_URL = process.env.NATS_URL ?? "nats://localhost:4222";
const sc = StringCodec();

let nc: NatsConnection | null = null;
let connecting = false;
let lastError: string | null = null;

/**
 * Get or create a NATS connection.
 * Returns null if NATS is unavailable — callers must handle gracefully.
 * Never throws. Never blocks the caller.
 */
export async function getNatsConnection(): Promise<NatsConnection | null> {
  if (nc && !nc.isClosed()) return nc;
  if (connecting) return null; // Don't pile on attempts

  connecting = true;
  try {
    nc = await connect({
      servers: NATS_URL,
      timeout: 2000,          // 2s connect timeout — fast fail
      maxReconnectAttempts: 3,
      reconnectTimeWait: 500,
      name: "openclaw-gateway",
    });
    lastError = null;
    console.log(`[nats-bridge] Connected to NATS at ${NATS_URL}`);

    // Clean up reference on close
    nc.closed().then(() => {
      nc = null;
      connecting = false;
    });
  } catch (err) {
    lastError = err instanceof Error ? err.message : String(err);
    nc = null;
    console.warn(`[nats-bridge] NATS unavailable — running in degraded mode: ${lastError}`);
  } finally {
    connecting = false;
  }
  return nc;
}

/**
 * Publish a message to a NATS subject.
 * Fire-and-forget — never throws, never blocks.
 */
export function publish(subject: string, payload: Record<string, unknown>): void {
  getNatsConnection().then((conn) => {
    if (!conn) return; // Silently skip if no connection
    try {
      conn.publish(subject, sc.encode(JSON.stringify(payload)));
    } catch (err) {
      // Ignore publish errors — NATS is best-effort here
    }
  }).catch(() => {});
}

export { sc };
```

### handler.ts (Main Hook Handler)

```typescript
// ~/.openclaw/hooks/nats-bridge/handler.ts
import type { InternalHookEvent } from "openclaw/plugin-sdk";
import { publish } from "./nats-client.js";

/**
 * NATS Bridge Hook Handler
 *
 * Maps OpenClaw hook events → NATS subject + payload.
 * Falls back gracefully (fire-and-forget) if NATS is unavailable.
 */
const handler = async (event: InternalHookEvent): Promise<void> => {
  const base = {
    sessionKey: event.sessionKey,
    timestamp: event.timestamp.toISOString(),
    type: event.type,
    action: event.action,
  };

  switch (`${event.type}:${event.action}`) {
    
    // ── Gateway lifecycle ──────────────────────────────────────────────
    case "gateway:startup": {
      publish("openclaw.gateway.startup", {
        ...base,
        workspaceDir: (event.context as any).workspaceDir,
      });
      break;
    }

    // ── Commands (/new, /reset, /stop, etc.) ──────────────────────────
    case "command:new":
    case "command:reset":
    case "command:stop": {
      const subject = `openclaw.commands.${event.action}`;
      publish(subject, {
        ...base,
        senderId: event.context.senderId ?? "unknown",
        source: event.context.commandSource ?? "unknown",
      });
      // Also publish on generic commands subject
      publish("openclaw.commands.event", { ...base });
      break;
    }

    // Catch-all for any other commands
    case "command": {
      publish(`openclaw.commands.${event.action}`, {
        ...base,
        senderId: event.context.senderId ?? "unknown",
      });
      break;
    }

    // ── Inbound messages ──────────────────────────────────────────────
    case "message:received": {
      const ctx = event.context as any;
      publish("openclaw.messages.received", {
        ...base,
        from: ctx.from,
        content: ctx.content?.slice(0, 500), // Truncate for NATS
        channelId: ctx.channelId,
        conversationId: ctx.conversationId,
        messageId: ctx.messageId,
        isGroup: ctx.isGroup,
        groupId: ctx.groupId,
      });
      // Per-channel subject for filtering
      if (ctx.channelId) {
        publish(`openclaw.channels.${ctx.channelId}.received`, {
          ...base,
          from: ctx.from,
          messageId: ctx.messageId,
        });
      }
      break;
    }

    // ── Outbound messages ─────────────────────────────────────────────
    case "message:sent": {
      const ctx = event.context as any;
      publish("openclaw.messages.sent", {
        ...base,
        to: ctx.to,
        channelId: ctx.channelId,
        success: ctx.success,
        error: ctx.error,
        isGroup: ctx.isGroup,
      });
      break;
    }

    // ── Audio transcriptions ──────────────────────────────────────────
    case "message:transcribed": {
      const ctx = event.context as any;
      publish("openclaw.messages.transcribed", {
        ...base,
        channelId: ctx.channelId,
        transcript: ctx.transcript?.slice(0, 1000),
        mediaType: ctx.mediaType,
      });
      break;
    }

    // ── Agent bootstrap (new agent session starts) ────────────────────
    case "agent:bootstrap": {
      const ctx = event.context as any;
      // Detect which agent bootstrapped from sessionKey or agentId
      const agentName = detectAgentName(ctx.agentId ?? event.sessionKey);
      publish("openclaw.agents.bootstrap", {
        ...base,
        agentId: ctx.agentId,
        agentName,
        workspaceDir: ctx.workspaceDir,
      });
      if (agentName) {
        publish(`openclaw.agents.${agentName}.bootstrap`, { ...base });
      }
      break;
    }

    default:
      // Unknown event — publish to catch-all for observability
      publish(`openclaw.events.${event.type}.${event.action}`, base);
  }
};

/**
 * Derive a human agent name from agentId or sessionKey.
 * Maps known workspace paths/IDs to agent names.
 */
function detectAgentName(agentIdOrKey: string | undefined): string | null {
  if (!agentIdOrKey) return null;
  const s = agentIdOrKey.toLowerCase();
  if (s.includes("macklemore") || s.includes("mack")) return "macklemore";
  if (s.includes("lenny")) return "lenny";
  if (s.includes("winnie")) return "winnie";
  if (s.includes("rosie")) return "rosie";
  return null;
}

export default handler;
```

---

## 5. Cross-Agent Inbox via NATS (Replaces file-based agent-inboxes/)

### Publishing to an Agent's Inbox

From any agent or hook:

```typescript
// Send a task directly to Lenny's inbox via NATS
import { publish } from "~/.openclaw/hooks/nats-bridge/nats-client.js";

publish("openclaw.agents.lenny.inbox", {
  from: "macklemore",
  timestamp: new Date().toISOString(),
  priority: "high",
  task: "Run QA on the nats-bridge hook before enabling in production",
  context: { hookPath: "~/.openclaw/hooks/nats-bridge" },
  replySubject: "openclaw.agents.macklemore.inbox", // Optional return address
});
```

### Subscribing to Your Inbox (Agent-Side Script)

```typescript
// ~/.openclaw/workspace/scripts/nats-inbox-listener.ts
// Run: npx tsx nats-inbox-listener.ts macklemore
import { connect, StringCodec, AckPolicy } from "nats";

const agentName = process.argv[2] ?? "macklemore";
const sc = StringCodec();

const nc = await connect({ servers: "nats://localhost:4222" });
const js = nc.jetstream();

// Durable consumer — picks up where it left off on restart
const sub = await js.subscribe(`openclaw.agents.${agentName}.inbox`, {
  config: {
    durable_name: `${agentName}-inbox-consumer`,
    ack_policy: AckPolicy.Explicit,
    deliver_subject: `_deliver.${agentName}.inbox`,
    max_deliver: 3,
    ack_wait: 30_000_000_000, // 30s in nanoseconds
  },
});

console.log(`[${agentName}] Listening on openclaw.agents.${agentName}.inbox`);

for await (const msg of sub) {
  try {
    const payload = JSON.parse(sc.decode(msg.data));
    console.log(`[${agentName}] Inbox message from ${payload.from}:`, payload.task);
    
    // Process task...
    await processTask(payload);
    
    msg.ack(); // ACK only after successful processing
  } catch (err) {
    msg.nak(); // NACK → NATS will redeliver
  }
}
```

---

## 6. Fallback Behavior When NATS Is Down

The hook is designed to **never block or error** regardless of NATS state:

| Scenario | Behavior |
|----------|----------|
| NATS unreachable on startup | `connect()` times out in 2s, `nc = null`, warning logged, continues |
| NATS goes down mid-session | `nc.isClosed()` detected, reconnect attempted 3x, then degraded mode |
| Publish with no connection | `publish()` calls `getNatsConnection()` → returns null → silently no-ops |
| `nats` npm not installed | Hook install step fails explicitly with clear error before enabling |
| JetStream stream missing | Messages go to core NATS (ephemeral), no crash |

### Existing File-Based Fallback

During NATS outages, file-based coordination continues unchanged:
- `BACKLOG.md` still works
- `agent-inboxes/` still works  
- `status/*.json` still works

NATS is additive, not a replacement (until fully proven stable).

---

## 7. Install & Setup Steps

### Step 1: Fix JetStream store_dir (macOS path)

```bash
# The existing config has a Linux path; fix for macOS
cat /Users/mfethe/openclaw-shared/workspace/scripts/nats.conf
# Verify store_dir is /Users/mfethe/... not /home/...
# If wrong:
sed -i '' 's|/home/michael-fethe/|/Users/mfethe/|g' \
  /Users/mfethe/openclaw-shared/workspace/scripts/nats.conf

# Create the data dir if missing
mkdir -p /Users/mfethe/.openclaw/nats-data
```

### Step 2: Create JetStream Streams

```bash
# Verify NATS is up
nats server ping

# Create streams (run once)
nats stream add OPENCLAW \
  --subjects "openclaw.>" \
  --storage file \
  --retention limits \
  --max-age 7d \
  --max-msgs 100000 \
  --discard old \
  --replicas 1

nats stream add AGENT_INBOXES \
  --subjects "openclaw.agents.*.inbox" \
  --storage file \
  --retention workqueue \
  --max-age 24h \
  --replicas 1

nats stream ls  # Verify
```

### Step 3: Install the Hook Pack

```bash
mkdir -p ~/.openclaw/hooks/nats-bridge
cd ~/.openclaw/hooks/nats-bridge

# Create the 4 files (HOOK.md, handler.ts, nats-client.ts, package.json)
# as defined in Section 4 above

npm install
openclaw hooks install ~/.openclaw/hooks/nats-bridge
openclaw hooks enable nats-bridge
openclaw gateway restart
```

### Step 4: Verify

```bash
# Watch all OpenClaw events live
nats sub "openclaw.>"

# In another terminal, trigger a /new command in Telegram
# Should see: openclaw.commands.new payload printed

# Test agent inbox
nats pub "openclaw.agents.macklemore.inbox" \
  '{"from":"test","task":"ping","timestamp":"2026-03-21T00:00:00Z"}'
```

---

## 8. NATS JetStream vs Core NATS — Decision

| Feature | Core NATS | JetStream |
|---------|-----------|-----------|
| Persistence | ❌ ephemeral | ✅ disk-backed |
| Message replay | ❌ | ✅ (from any offset) |
| At-least-once delivery | ❌ | ✅ (with ACK) |
| Work queues | ❌ | ✅ |
| Lag tracking | ❌ | ✅ |
| Complexity | Low | Medium |
| CPU/Memory | Minimal | Low (local) |

**Decision: Use JetStream for agent inboxes (reliability critical), core NATS for gateway telemetry events (ephemeral OK).**

Agent inbox messages that aren't ACK'd get redelivered (up to `max_deliver: 3`). This ensures a task dispatched to Lenny while Lenny is offline gets delivered when Lenny's listener reconnects.

---

## 9. Future Extensions

### 9a. Agent Status Broadcasting

```typescript
// Each agent publishes heartbeat on startup and every N minutes
publish("openclaw.agents.macklemore.status", {
  agent: "macklemore",
  status: "online",
  currentTask: "nats-bridge setup",
  timestamp: new Date().toISOString(),
});
```

### 9b. Decision Board (Replace chat-based escalations)

```typescript
// Publish a decision needed event
publish("openclaw.coordination.decision_needed", {
  from: "macklemore",
  deadline: "2026-03-22T00:00:00Z",
  options: ["deploy now", "wait for review"],
  default: "wait for review",
  context: "NATS hook ready for production. QA pass required first.",
});

// Lenny subscribes and auto-picks up QA tasks from this
```

### 9c. Backlog Sync via NATS

Instead of polling BACKLOG.md, agents publish mutations:
```
openclaw.coordination.backlog.task.claimed   → {taskId, agentName}
openclaw.coordination.backlog.task.completed → {taskId, result}
openclaw.coordination.backlog.task.added     → {task, priority, owner}
```

---

## 10. Summary

| Item | Status |
|------|--------|
| NATS server | ✅ Running (v2.12.4, JetStream enabled) |
| NATS CLI | ✅ Available |
| nats npm package | ❌ Not installed — needed for hook |
| Hook events available | ✅ 8 event types fully documented |
| JetStream streams | ❌ Need creation (one-time setup) |
| Hook implementation | ✅ Fully designed, ready to write |
| Install steps | ✅ Documented above |
| Fallback behavior | ✅ Fire-and-forget, graceful degradation |

**Minimal setup to get running:**
1. `npm install nats` in hook dir
2. Create 2 JetStream streams (5 minutes)
3. Install + enable the hook pack
4. Restart gateway

**Zero risk:** Hook is completely fire-and-forget. If NATS is down, it logs a warning and continues. Current file-based coordination is unaffected.
