# Talon — Multi-Gateway Command Center Architecture

## Product Vision
A single iOS app that connects to 10-20+ OpenClaw gateways simultaneously and provides a **real-time, live** dashboard of everything happening across your entire agent fleet.

**Key differentiator:** Not stale data from a database — live WebSocket streams from every gateway.

## Gateway Protocol Methods Available

Each gateway connection gives us access to these RPC methods:

### Session Monitoring (LIVE)
- `sessions.list` — List all sessions with filters (active, by agent, by label, search)
  - `includeDerivedTitles` — first user message as title
  - `includeLastMessage` — latest message preview
  - `activeMinutes` — filter to recently active
- `sessions.preview` — Bulk preview of session content
- `sessions.resolve` — Find specific session by key/label/agent
- `sessions.usage` — Token usage, cost, model breakdown per session
- `sessions.patch` — Modify session settings (model, thinking level, etc.)
- `sessions.reset` / `sessions.delete` / `sessions.compact`

### Chat (LIVE streaming)
- `chat.send` — Send message to any session, get streaming response
- `chat.history` — Full conversation history for a session
- `chat.inject` — Inject system events into sessions
- `chat.abort` — Cancel an in-progress agent turn
- **Chat events** stream via WebSocket: `state: delta | final | aborted | error`

### Agent Events (LIVE streaming)
- `AgentEvent` stream: runId, seq, stream name, timestamp, data
- Real-time tool calls, reasoning, output as it happens

### Cron Jobs
- `cron.list` — All scheduled jobs with state (next run, last run, status, errors)
- `cron.add/update/remove` — Full CRUD
- `cron.run` — Trigger immediately
- `cron.runs` — Run history with duration, status, errors

### Gateway Health
- `snapshot` — Presence (connected clients), health, uptime, auth mode, config
- `PresenceEntry` — Per-client: host, IP, version, platform, device, mode, last input time, roles

### Node Management
- `node.list` / `node.invoke` — See and command all connected nodes

## App Architecture

```
┌─────────────────────────────────────────┐
│              Talon iOS App              │
├─────────────────────────────────────────┤
│                                         │
│  ┌──────────────────────────────────┐   │
│  │     GatewayManager (singleton)    │   │
│  │  - Manages N gateway connections  │   │
│  │  - Connection pool + health       │   │
│  │  - Reconnect + background wake    │   │
│  └──────┬───────────────────────────┘   │
│         │                               │
│  ┌──────┴───────────────────────────┐   │
│  │   GatewayConnection (per-gw)      │   │
│  │  - WebSocket (URLSessionTask)     │   │
│  │  - RPC request/response tracking  │   │
│  │  - Event stream subscription      │   │
│  │  - Auth (token + Ed25519 sig)     │   │
│  │  - Auto-reconnect w/ backoff     │   │
│  └──────┬───────────────────────────┘   │
│         │                               │
│  ┌──────┴───────────────────────────┐   │
│  │         Data Layer                │   │
│  │  - SessionStore (live + cached)   │   │
│  │  - CronStore                      │   │
│  │  - PresenceStore                  │   │
│  │  - EventStream (agent events)     │   │
│  │  - ChatStore (per session)        │   │
│  └──────┬───────────────────────────┘   │
│         │                               │
│  ┌──────┴───────────────────────────┐   │
│  │            UI Layer               │   │
│  │                                   │   │
│  │  Tab 1: Dashboard                 │   │
│  │  - Gateway grid (status cards)    │   │
│  │  - Active session count           │   │
│  │  - Live agent activity feed       │   │
│  │  - Cost/token summary             │   │
│  │                                   │   │
│  │  Tab 2: Sessions                  │   │
│  │  - Unified list across gateways   │   │
│  │  - Filter by gateway/agent/status │   │
│  │  - Last message preview           │   │
│  │  - Tap → full chat history        │   │
│  │  - Send messages to any session   │   │
│  │                                   │   │
│  │  Tab 3: Activity / Audit Trail    │   │
│  │  - Chronological event stream     │   │
│  │  - Tool calls, sends, errors      │   │
│  │  - Filter by gateway/agent/type   │   │
│  │  - Deep dive: tap for full run    │   │
│  │                                   │   │
│  │  Tab 4: Cron / Scheduled          │   │
│  │  - All cron jobs across gateways  │   │
│  │  - Status, next run, errors       │   │
│  │  - Run now / disable / edit       │   │
│  │                                   │   │
│  │  Tab 5: Settings                  │   │
│  │  - Gateway management (add/edit)  │   │
│  │  - Node capabilities config       │   │
│  │  - Notification preferences       │   │
│  └───────────────────────────────────┘   │
│                                         │
└─────────────────────────────────────────┘
```

## Data Freshness Strategy

**Problem:** Stale data is the #1 UX killer. Users must see LIVE state.

**Solution: Hybrid polling + streaming**

1. **Initial load:** RPC call `sessions.list` + `snapshot` on connect
2. **Streaming:** Subscribe to `chat` + `agent` events for real-time updates
3. **Periodic refresh:** Poll `sessions.list` every 15s for session list changes
4. **On-demand:** Pull `chat.history` + `sessions.usage` when user taps into a session
5. **Presence heartbeat:** Gateway sends presence updates automatically
6. **Staleness indicator:** Show "last updated Xs ago" on every data card

**Key rule:** If data is >30s old, show a warning badge. If >5min, show it grayed out with "stale" label.

## Multi-Gateway Connection Model

```swift
class GatewayManager: ObservableObject {
    @Published var gateways: [GatewayConnection] = []
    
    // Unified views across all gateways
    var allSessions: [UnifiedSession] { ... }
    var allCronJobs: [UnifiedCronJob] { ... }
    var activityFeed: [ActivityEvent] { ... }
    
    func addGateway(url: String, token: String, name: String)
    func removeGateway(id: UUID)
    func refreshAll()
}

class GatewayConnection: ObservableObject, Identifiable {
    let id = UUID()
    let name: String
    let url: String
    
    @Published var status: ConnectionStatus
    @Published var sessions: [Session] = []
    @Published var cronJobs: [CronJob] = []
    @Published var presence: [PresenceEntry] = []
    @Published var health: HealthSnapshot?
    
    // RPC methods
    func listSessions(activeMinutes: Int?) async -> [Session]
    func chatHistory(sessionKey: String, limit: Int?) async -> [Message]
    func chatSend(sessionKey: String, message: String) async -> ChatEvent
    func chatAbort(sessionKey: String) async
    func listCron(includeDisabled: Bool) async -> [CronJob]
    func runCron(jobId: String) async
    func getSnapshot() async -> GatewaySnapshot
    func getUsage(sessionKey: String?) async -> UsageReport
}
```

## Screens (Detailed)

### Dashboard (Home)
- Grid of gateway cards: name, status dot (🟢🟡🔴), active sessions, uptime
- "Fleet stats": total sessions, total tokens today, estimated cost
- Live activity ticker: scrolling feed of latest events across all gateways
- Tap gateway card → gateway detail with all its sessions

### Sessions Browser
- Segmented: All | Active | By Gateway | By Agent
- Each row: session key, agent emoji, last message preview, timestamp, gateway badge
- Swipe actions: Reset, Delete, Compact
- Pull to refresh (but auto-refreshes every 15s)
- Tap → ChatDetailView with full history + ability to send messages

### Chat Detail
- Full conversation history with role-colored bubbles
- Live streaming of agent responses (delta events)
- Send bar at bottom
- Top bar: session key, model, thinking level, token usage
- Action menu: abort, compact, reset, change model

### Audit Trail
- Infinite scroll of events, newest first
- Each event: timestamp, gateway badge, agent emoji, event type, summary
- Types: chat.final, tool.call, tool.result, cron.run, error, session.created
- Filter chips: gateway, agent, event type, time range
- Tap → event detail (full payload, tool args, response)

### Cron Manager
- List grouped by gateway
- Each: name, schedule (human readable), next run, last status (✅/❌/⏭️)
- Consecutive error count highlighted in red
- Swipe: Run Now, Disable, Delete
- Tap → job detail with run history

## Implementation Phases

### Phase A: Multi-Gateway Core (THIS WEEK)
1. `GatewayManager` + `GatewayConnection` classes
2. Multi-gateway WebSocket pool with independent reconnect
3. Gateway add/edit/remove UI in Settings
4. Unified session list across all gateways
5. Test with our 4 gateways (Mack, Winnie, Rosie, Lenny)

### Phase B: Live Dashboard + Sessions
1. Dashboard home screen with gateway grid
2. Session browser with real-time updates
3. Chat detail view with streaming
4. Send messages to any session from the app

### Phase C: Audit Trail + Cron
1. Event stream aggregation
2. Audit trail view with filtering
3. Cron job management
4. Usage/cost tracking

### Phase D: Polish + Background
1. Push notifications for errors/alerts
2. Background refresh
3. Widget for iOS home screen (session count, status)
4. Shortcuts integration
