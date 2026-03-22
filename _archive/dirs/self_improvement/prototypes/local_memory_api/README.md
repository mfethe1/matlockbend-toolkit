# local_memory_api (prototype)

Goal: a **local-only**, small, reversible scaffold for a mem0-style memory API:
- SQLite storage (no hosted services)
- minimal CRUD + semantic search placeholder
- feature-flagged embedding provider (`MEMORY_EMBED_PROVIDER=local|openai|none`, plus optional custom callable)
- provider-level embedding telemetry (`calls`, `latency_ms_total`, `latency_ms_avg`) via `MemoryStore.get_embedding_stats()`
- deterministic write-normalization hooks (SimpleMem-inspired) later

This is *not* wired into OpenClaw yet — it’s just a harness we can evolve.

## Run

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python demo.py
python benchmark_gate.py
python benchmark_scenarios.py
python benchmark_trend_diff.py
```

`benchmark_gate.py` now includes built-in trend regression checks (latest snapshot vs prior) and auto-skips semantic/hybrid threshold gating when `MEMORY_EMBED_PROVIDER=none`.

