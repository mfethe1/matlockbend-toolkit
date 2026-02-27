# Open-Source Improvement Sweep Findings (2026-02-26)

## 1. NanoClaw / Container Isolation
- **Source:** https://github.com/qwibitai/nanoclaw
- **Idea:** A lightweight OpenClaw alternative running in containers for true OS-level isolation rather than just application-level allowlists. Connects via WhatsApp, has memory, scheduled jobs, and runs directly on Anthropic's Agents SDK.
- **Evaluation:** High impact for security and preventing tool runaway. High implementation risk if applied to the entire OpenClaw monolith.
- **Reversibility:** High if done incrementally (e.g., isolating specific skills like MCP servers).

## 2. Context Rot & Lossy Compaction in OpenClaw
- **Source:** Reddit `r/AI_Agents` and `r/LocalLLaMA`
- **Idea:** OpenClaw's default memory "forgets" important AGENTS.md instructions because they get buried in context rot, and compaction is lossy.
- **Evaluation:** High impact for agent reliability and adherence to SOUL/IDENTITY over long sessions.
- **Reversibility:** High (we already use memU/SuperMemory, but we need to ensure core files are injected dynamically).

## 3. JetStream vs Postgres CAS for Multi-Agent State
- **Source:** https://github.com/Intelligent-Internet/CommonGround
- **Idea:** Use Postgres as the authoritative source of truth enforcing turn_epoch CAS locks, while NATS JetStream serves purely as a pure wakeup doorbell. This removes distributed-message reordering issues that cause split-brain states.
- **Evaluation:** High impact for multi-agent reliability and avoiding race conditions.
- **Reversibility:** Medium (requires architectural adjustments to how our agents listen to JetStream vs poll Postgres).

## Idea Fusion: The "Doorbell" Architecture
Combine Postgres CAS locks with a local memU layer for authoritative state, while using NATS JetStream purely for doorbell wakeups.
- **Experiment:** Set up a lightweight NATS container just for doorbell pings (no payload data in NATS). Move all state and payload data to Postgres with CAS locks. Test it with two agents trying to claim the same backlog item. Reversible by reverting to full NATS payloads if it's too slow.

## 4. Bespoke "Skills over Features" (NanoClaw Architecture)
- **Source:** https://venturebeat.com/orchestration/nanoclaw-solves-one-of-openclaws-biggest-security-issues-and-its-already
- **Idea:** Instead of adding application features to a monolithic codebase, use Claude Code to dynamically rewrite the local source code to inject capabilities (e.g., `/add-telegram`).
- **Evaluation:** High impact for maintaining a minimal codebase (~500 lines). Reduces attack vectors.
- **Reversibility:** High if implemented as a separate module or specific skill.

## New Idea Fusion: The "Containerized Doorbell"
Combine NanoClaw's strict OS-level container isolation with the NATS JetStream doorbell architecture (Backlog C18).
- **Experiment:** Wrap the NATS JetStream listener in a minimal, read-only Docker container. Its only job is to listen for doorbell pings and signal the main Postgres-backed worker via IPC. Even if the doorbell listener is compromised by a malicious payload on the bus, it has zero access to the host filesystem or the Postgres database.