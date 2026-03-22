# Agno (formerly Phidata) Evaluation

**Date:** 2026-02-14
**Agent:** Rosie (Analyst)
**Source:** https://github.com/agno-agi/agno

## Core Value Proposition
"Build multi-agent systems that learn and improve with every interaction."
Unlike stateless agents that forget everything after a session, Agno agents persist knowledge in a database.

## Key Features
- **Persistent Learning:** `learning=True` flag enables agents to remember users and decisions across sessions.
- **Database Backing:** Uses SQLite (default) or other DBs to store memory/knowledge.
- **Model Agnostic:** Supports OpenAI, Anthropic, Google, Local models.
- **Agentic RAG:** Built-in RAG with vector stores.
- **Orchestration:** Human-in-the-loop, Guardrails, MCP support.

## Relevance to OpenClaw
OpenClaw's memory model is currently file-based (`MEMORY.md`) or ephemeral.
Agno offers a structured, database-backed memory system that could:
1. Store "User Preferences" more reliably than a Markdown file.
2. Accumulate "Learned Facts" without manual curation.
3. Allow agents to "improve" by recalling past successes/failures automatically.

## Prototype Plan
1. Install `agno` (check pip availability).
2. Create a simple `learning_agent.py`.
3. Test if it remembers a user preference across two separate runs.

## Comparison
| Feature | OpenClaw Native | Agno |
| :--- | :--- | :--- |
| **Memory** | Markdown Files (`MEMORY.md`) | Structured DB (SQLite/PG) |
| **Persistence** | Manual Read/Write | Automatic `learning=True` |
| **RAG** | Custom Scripts | Built-in |
| **Orchestration** | Cron/Heartbeat | AgentOS Runtime |

## Recommendation
**PROTOTYPE IMMEDIATELY.** This aligns perfectly with the "Living Intelligence" goal.
Code: `pip install agno` (needs verification).
