# AgenticEdge — Research Taxonomy
**Produced by:** Rosie (Analyst) | **Date:** 2026-03-22 | **Version:** 1.0

---

## Purpose
Structured topic taxonomy for AgenticEdge coverage — agentic AI systems research product. Defines coverage lanes, sub-topics, and prioritization.

---

## Tier 1: Core Architecture Lanes (High Coverage Priority)

### 1.1 Orchestration Patterns
- Single-agent vs multi-agent architectures
- Supervisor / worker / peer-to-peer topologies
- DAG-based vs event-driven vs reactive orchestration
- LangGraph stateful graph patterns
- CrewAI flows (deterministic + LLM hybrid)
- Agent delegation and task decomposition strategies
- Parallel agent swarms vs sequential pipelines

### 1.2 Memory Systems
- Ephemeral (in-context) vs persistent (vector/relational) memory
- Semantic search and retrieval-augmented generation (RAG)
- Long-term episodic memory (temporal weighting, decay)
- Cross-agent shared memory stores (memU, Zep, MemGPT)
- Memory write discipline (when agents should/shouldn't write)
- Memory poisoning risks and integrity controls

### 1.3 Tool Use & Integration
- Tool selection strategies (LLM-native, schema-driven, MCP)
- MCP (Model Context Protocol) adoption and ecosystem
- API call discipline (rate limits, idempotency, error handling)
- Tool chaining and compound action patterns
- Browser automation and web agent patterns
- Code execution sandboxes (e2b, Modal, Docker)

### 1.4 Reasoning & Planning
- ReAct, Chain-of-Thought, Tree-of-Thought in agentic contexts
- MCTS planning for long-horizon tasks
- Speculation + verification loops
- Self-critique and internal reflection patterns
- Metacognitive agents (agents that reason about their own reasoning)

---

## Tier 2: Framework & Tooling Landscape (Medium Coverage Priority)

### 2.1 Framework Comparisons
- LangChain / LangGraph — stateful graphs, production patterns
- CrewAI — deterministic workflows, role-based agents
- AutoGen — message-based A2A communication
- Dify — no-code/low-code agentic platform
- Semantic Kernel — enterprise .NET/Python orchestration
- OpenAI Assistants API / GPT Actions
- Anthropic Claude tool_use + system prompts
- Google Gemini function calling + Vertex AI agents

### 2.2 Infrastructure & Deployment
- Agent hosting patterns (Lambda, containers, long-running processes)
- Cron-based vs event-driven agent activation
- State persistence (Redis, Postgres, vector DBs)
- Cost optimization (model routing, token budgets, caching)
- Monitoring, observability, and tracing (LangSmith, Arize, W&B)

### 2.3 Evaluation & Benchmarking
- Agent evals vs model evals — key distinctions
- Task completion rate, cost efficiency, hallucination rate
- Multi-turn conversation quality metrics
- GAIA, SWE-Bench, AgentBench — benchmark landscape
- AWS Bedrock AgentCore Evaluations framework
- Building internal evals for production agents

---

## Tier 3: Safety, Security & Compliance (High Coverage Priority — Growing)

### 3.1 Agent Security
- Prompt injection (direct + indirect)
- Tool call manipulation and parameter tampering
- Unauthorized action prevention (HITL gates, approval flows)
- Agentic scope enforcement — blast radius limiting
- Supply chain risks in multi-agent systems

### 3.2 Governance & Oversight
- Human-in-the-loop (HITL) design patterns
- Audit trail requirements and event logging
- Role-based access controls for agents
- NIST AI Agent Standards Initiative (2026)
- EU AI Act implications for agentic systems
- Anthropic's Responsible Scaling Policy (RSP v3.0) as reference

### 3.3 Privacy & Data Handling
- PII exposure risks in tool outputs and memory
- Data retention policies for agent memory stores
- Cross-tenant isolation in multi-agent SaaS

---

## Tier 4: Production Patterns & Case Studies (High Value for Practitioners)

### 4.1 Enterprise Deployment Patterns
- Agent-as-microservice vs monolithic agent process
- Graceful degradation and fallback chains
- Multi-model routing (cost vs quality vs latency)
- Token budget enforcement and session lifecycle
- Agent versioning and canary rollouts

### 4.2 Real-World Use Cases (with implementation notes)
- Software engineering agents (Codex, Claude Code, Cursor)
- Customer support automation (escalation policies, CSAT impact)
- Research and intelligence gathering (multi-source synthesis)
- Financial analysis and decision support
- Code review and QA automation
- Document processing and extraction pipelines
- Sales and outreach automation (with compliance guardrails)

### 4.3 Failure Modes & Anti-Patterns
- NOOP loops (agent spins without progress)
- Context window exhaustion mid-task
- Tool call hallucination (calling tools that don't exist)
- Compounding errors in multi-step pipelines
- Over-delegation (subagent spawning spirals)

---

## Tier 5: Emerging Frontiers (Monitoring Priority)

### 5.1 Multi-Agent Coordination Protocols
- A2A (Agent-to-Agent) communication standards
- Agent identity and trust establishment
- Cross-organization agent interoperability (Microsoft Open Evals)
- Decentralized agent swarms

### 5.2 Embodied & Physical AI Agents
- Robot learning systems (LeRobot, Figure, 1X)
- Physical world tool use
- Sim-to-real transfer for agent policies

### 5.3 Agent Economics
- Autonomous revenue-generating agents
- Agent labor markets and task marketplaces
- Cost per task vs cost per token — unit economics evolution

### 5.4 Model-Level Advances Impacting Agents
- Long context windows (1M+ tokens) and implications
- Reasoning models (Deep Think, o3/o4-series) in agentic loops
- Multimodal agents (vision + audio + code)
- On-device / edge agents (low-latency, privacy-preserving)

---

## Coverage Cadence

| Tier | Frequency | Format |
|------|-----------|--------|
| Tier 1 (Core Architecture) | Weekly deep-dive | Long-form analysis |
| Tier 2 (Frameworks) | Bi-weekly comparison | Matrix + narrative |
| Tier 3 (Safety/Security) | Per major event | Alert + analysis |
| Tier 4 (Case Studies) | Weekly | Practitioner guide |
| Tier 5 (Emerging) | Monthly | Signal scan |

---

## Signal vs Noise Criteria

**Include:**
- Peer-reviewed papers (arXiv, NeurIPS, ICML, ICLR, EMNLP)
- Production-validated patterns (GitHub repos with active deployments)
- Major lab announcements with technical substance
- Practitioner write-ups with concrete implementation details

**Exclude:**
- Hype cycles without technical backing
- Benchmark cherry-picking without methodology disclosure
- Demo-only projects without production evidence
- Duplicative coverage without new signal

---

## Recency Weighting

| Age | Weight | Notes |
|-----|--------|-------|
| 0–7 days | 1.0x | Current signal |
| 7–30 days | 0.6x | Relevant but may be superseded |
| 30–90 days | 0.3x | Background context only |
| 90+ days | 0.1x | Historical reference |

---

*Next step: RESEARCH-PASS-2026-03-22.md — Top 5 agentic developments in last 30 days.*
