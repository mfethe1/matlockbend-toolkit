# 2026-02-15 — Scout: MemAgent / MemEvolve / Pathway

## MemAgent (BytedTsinghua-SIA)
Source: https://github.com/BytedTsinghua-SIA/MemAgent

**What it is:** A long-context processing *framework + training recipe* (RLVR / RL-driven) that uses an agent-style memory mechanism to process arbitrarily long inputs with a fixed context window.

**Key claims (from README):**
- Extrapolates from 8K context trained on 32K text to **3.5M-token** QA tasks with <5% perf loss.
- 95%+ accuracy on 512K RULER.
- Provides `quickstart.py` for local vLLM deployment or online LLM endpoint.

**Practical fit for OpenClaw:**
- Likely **research-grade / GPU-heavy** if we want the RL-MemAgent models locally.
- As a *concept*, it’s more about **ultra-long document QA** than day-to-day business agent memory (which is more DB-backed, retrieval, summarization).

**Next step if we pursue:**
- Only worth it if we have a concrete need for multi-hundred-K token QA or we want to borrow the RLVR verification ideas.

## MemEvolve (bingreeky)
Source: https://github.com/bingreeky/MemEvolve

**What it is:** “Meta-evolution of agent memory systems” — evolves *both* memory content and the memory architecture/interface over time.

**What’s useful:**
- Provides a **unified codebase (EvolveLab)** for benchmarking multiple memory architectures.
- Explicitly frames memory as an interface Ω + memory base M_t, and evolves Ω.

**Practical fit for OpenClaw:**
- Good inspiration for “self-improvement loops” and memory policy evolution.
- Likely too heavy to integrate directly short-term; could be used as an offline eval harness for memory strategies.

**Next step if we pursue:**
- Extract their evaluation methodology and adapt to our agent loops (compare: mem0 vs custom vs ‘lightweight’).

## Pathway (pathwaycom)
Source: https://github.com/pathwaycom/pathway

**What it is:** Python ETL framework for **stream processing + real-time analytics + live LLM/RAG pipelines**, backed by a Rust incremental engine (differential dataflow).

**Practical fit for OpenClaw / JiraFlow:**
- Potentially useful for: “live signals” ingestion (logs, inbox, webhooks) → incremental transforms → alerting.
- Overkill if we just need cron + small scripts, but interesting if we want a **single streaming substrate** for multi-source monitoring.

**Next step if we pursue:**
- Identify one concrete pipeline (e.g., Railway logs → anomaly alerts) and compare effort vs current cron/heartbeat approach.
