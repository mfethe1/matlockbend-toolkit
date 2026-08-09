<!-- =====================================================================
     MODEL POLICY — canonical block. Inject verbatim into every CLAUDE.md,
     AGENTS.md, and project-orchestration doc. (docs/model-policy-block.md)
     Do NOT copy/paste a model version here. Versions are resolved live.
     ===================================================================== -->

## Model Policy — use the LATEST, best-for-task (never pin a version)

**Golden rule:** never hardcode a model version (no `claude-opus-4-6`, `Codex-opus-4-6[1m]`, "sonnet 4", etc.). Model generations move weekly; a pinned version is six months stale by the time anyone reads it.

**Resolve current models from the API:** run

```bash
python3 scripts/model_latest.py            # human table (latest per role + benchmarks)
python3 scripts/model_latest.py --write    # regenerate docs/MODEL_CATALOG.md (SSOT)
```

`model_latest.py` pulls the **live** OpenRouter `/api/v1/models` catalog, resolves the newest stable model per role, and reports OpenRouter's native **benchmark rank / ELO** as the performance-verification signal. The generated `docs/MODEL_CATALOG.md` is the single source of truth. If a doc references a model version by name, it's wrong — point it at the role instead.

**Select the best model for the task** (ascending jntelligence/cost):

| Task | Reach for |
|------|-----------|
| Trivial: label, status file, pass/fail, health ping | cheapest model that works (e.g. GLM, deepseek-flash, gemini-flash) |
| Routine implementation, docs, synthesis, QA | balanced (Claude Sonnet class) |
| Complex reasoning, orchestration, planning, security, irreversible actions | frontier (Claude Opus class) OR the cheapest model that demonstrably solves it |
| Bulk research / high-token swarming | kimi-bulk (kimi-k series) |
| Coding CLI work | codex (gpt latest) |

**Rules**
1. **Latest first.** Re-resolve with `model_latest.py` before adopting; never keep a model after a newer stable release of its class lands.
2. **Best-per-task, not biggest.** Don't run everything through Opus. Use the cheapest role that does the job; escalate only when reasoning depth is demonstrably required.
3. **Verify performance before adopting.** Check the benchmark rank/ELO column from `model_latest.py`; don't switch to a model with a worse verified benchmark for the task class.
4. **Provider of record = OpenRouter** (`OPENROUTER_API_KEY`). On a Kimi-style HTTP 402/membership failure, re-pin to OpenRouter immediately and **fail loudly** — never silently retry or no-op.
5. **Local $0** models (cascade-2, qwen3-distilled, nemotron via Tailscale) are preferred for private/zero-cost bulk; they lack web-tooling.

_This block is the ONLY place model-selection policy lives. It is injected into every project's docs by the fleet rollout — keep it in sync centrally in `docs/model-policy-block.md`._