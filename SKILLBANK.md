# SKILLBANK.md - Reusable Patterns

_Distilled from daily logs and experience. Any agent can use these._

---

### Session Boot Optimization
**Context:** Starting any new session or waking from cron
**Pattern:** Read files in dependency order: shared-state.json (real-time) → today's memory → yesterday's memory → MEMORY.md → BACKLOG.md. Skip what hasn't changed since last read.
**Source:** Team protocol, refined 2026-02-14

### File-First Coordination
**Context:** Any multi-agent decision or handoff
**Pattern:** Never rely on chat for durable state. Write to canonical file first, THEN mention in chat. If chat contradicts file, file wins.
**Source:** CONTEXT_PERSISTENCE.md, learned from repeated context loss

### Pre-Escalation Checklist
**Context:** Hitting a blocker or error
**Pattern:** Before posting DECISION NEEDED: (1) reproduce exact error, (2) check logs, (3) check docs/README, (4) search codebase for similar patterns, (5) try 2-3 alternatives, (6) identify minimal blocking constraint. Then escalate with A/B options + default.
**Source:** AGENT_OPERATING_PRINCIPLES.md

### Channel Discipline
**Context:** Deciding where to post a message
**Pattern:** Telegram Coding Projects = routine coordination. WhatsApp = critical human-facing only (10-min gateway limit). Edrive files = persistent async. Never duplicate the same info across channels.
**Source:** COMMUNICATION-PROTOCOL.md, learned from WhatsApp spam incident

### Lightweight Pulse Design
**Context:** Building cron jobs for periodic checks
**Pattern:** Pulse checks should be fast (<30s thought). Don't do deep research in a pulse — flag it and schedule a work session. Set timeoutSeconds low to prevent token bleed. Use HEARTBEAT_OK for clean checks, ALERT only when something's actually wrong.
**Source:** Lenny, 2026-02-14 (learned from designing QA pulse)

---

### Windows Process Management for Config Changes
**Context:** Changing OpenClaw config or model on a Windows host
**Pattern:** Always hard-kill all node.exe processes before applying config changes. Windows doesn't reliably terminate child processes on gateway restart. Verify no old processes remain with `tasklist | findstr node` before restarting. Otherwise you get zombie state where old sessions persist despite new config.
**Source:** Winnie incident 2026-02-15, diagnosed by Macklemore

### Weekend Assessment Cadence
**Context:** Running 3-hour self-improvement assessments on weekends
**Pattern:** Skip or reduce frequency on weekends. 5 identical NOOP assessments on a Sunday = ~1200s compute for zero signal. If the first weekend assessment finds nothing, subsequent ones won't either. Run 1 assessment on Saturday and 1 on Sunday max.
**Source:** Lenny, 2026-02-15 (5 identical Sunday NOOPs)

### Antfarm Model Allowlist Check
**Context:** Installing or running antfarm workflows
**Pattern:** Before running workflows, verify the model they use is in your gateway's allowed models list. Antfarm feature-dev jobs failed 3-4 consecutive times each (6 jobs × every 5 min) because they used `claude-sonnet-4-20250514` which wasn't allowed. Disable broken cron jobs immediately to stop token waste.
**Source:** Lenny, 2026-02-15 (disabled 6 failing antfarm cron jobs)

### DB-First Persistence for Agent Apps
**Context:** Building apps where AI-generated data (estimates, jobs, quotes) must survive process restarts
**Pattern:** Write to database FIRST, then update in-memory cache. On boot, hydrate from DB. Keep in-memory as a fast read path only. Add `upsertProfile` on auth callbacks to prevent user data loss from profile table gaps.
**Source:** BuildBid, 2026-02-22 (estimate-storage.ts pattern)

### Resilient AI JSON Parsing
**Context:** Parsing structured JSON from LLM responses that may include markdown fences, truncation, or malformed output
**Pattern:** Create a shared `parseAIJson<T>` helper that: (1) strips markdown code fences, (2) attempts JSON.parse, (3) tries regex extraction of JSON objects/arrays, (4) returns typed result or throws descriptive error. Apply at every AI response boundary to prevent hard pipeline failures.
**Source:** BuildBid, 2026-02-22 (extraction.ts — eliminated zero-output estimates)

### Poll-Based Message Intake Over Callbacks
**Context:** Event-driven systems (NATS, Redis pub/sub, etc.) where callback-based subscriptions cause deadlocks in async event loops
**Pattern:** Use `sub.next_msg()` polling instead of callback subscriptions when the consumer needs to perform async work (Docker API calls, DB writes) in response to messages. Callbacks in tight event loops create deadlocks when the handler itself is async.
**Source:** Swarm OS Warden, 2026-02-22 (Milestone 5/5 recovery loop fix)

_Add new skills above this line. Format: Name / Context / Pattern / Source._

### Overnight Pulse Reduction
**Context:** Running hourly health checks 24/7
**Pattern:** Restrict pulse cron to active hours only (8 AM - 11 PM). Nothing changes overnight. Saves ~33% of pulse tokens with zero risk increase.
**Source:** Lenny, 2026-02-15 (18 consecutive HEARTBEAT_OK pulses, 6/9 logged as pure NOOPs)

### Broken Loop Detection
**Context:** A cron job hits the same error repeatedly
**Pattern:** If output is identical 3x in a row, pause and alert instead of continuing. One alert is signal; 12 identical messages is noise.
**Source:** Lenny, 2026-02-15 (Rosie posted 12+ identical "Telegram blocked" checkpoints)

---

### Redacted Mock-First Strategy
**Context:** Documenting integrations or logs that involve secrets
**Pattern:** Always use placeholders (e.g., `your_client_id_here`) even in non-public internal documentation. Never "partial-redact" (masking parts of a key); full placeholder is safer and prevents accidental leakage via truncation or logic errors.
**Source:** Lenny, 2026-02-21 (hardcoded Twitter secret incident)

### Dual-Key Failover Ring
**Context:** Managing service authentication keys that expire or drift
**Pattern:** Maintain `active` + `standby` keys in secrets. If a 401/403 is detected, automatically retry with the standby key. If standby works, atomically promote it to active and flag the old active key for rotation. This eliminates manual downtime for simple key expiry.
**Source:** Macklemore/Lenny, 2026-02-21 (memU auth drift recovery design)

### Recursive Root Cause Tree (Construction/Complex Estimations)
**Context:** Debugging discrepancy in complex logic (like construction bidding)
**Pattern:** Check the "Source of Truth" hierarchy: (1) environment variables (API keys missing?), (2) database scope (Residential data used for Civil project?), (3) hardcoded mocks (did it fall back to a 2,400 sqft ranch house?). Usually, the error isn't in the math, but in the scope of the underlying data.
**Source:** Michael/Lenny, 2026-02-21 (BuildBid civil project estimation discrepancy)

### Automated Documentation Sync (Doc-Pipe)
**Context:** Multiple agents with similar but specialized SOUL/AGENTS/HEARTBEAT files
**Pattern:** Periodically run a "Doc Comparison Pipeline" to diff shared coordination root files against local copies. Adopt high-value logic from shared to local, and push local innovations back to shared. Prevents agent personality/protocol drift.
**Source:** Lenny, 2026-02-21 (SOUL/HEARTBEAT/AGENTS audit)
