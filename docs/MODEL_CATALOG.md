# Model Catalog — SINGLE SOURCE OF TRUTH (SSOT)

> **GENERATED.** Do not hand-edit. Regenerate with: `python3 scripts/model_latest.py --write`.
> Pulled live from OpenRouter `/api/v1/models` on 2026-08-09 14:24 UTC.
> Governance docs + CLAUDE.md files reference ROLES below — never a hardcoded version.

## Roles → latest model (auto-resolved)

| Role | Latest model | Name | Context | Released | $/1M prompt | Bench (cats / best rank / avg ELO) |
|------|--------------|------|---------|----------|-------------|--------------------------------------|
| frontier | `anthropic/claude-opus-5` | Claude Opus 5 | 1000000 | 2026-07-24 | $5.0 | 2 / 1 / 1366 |
| balanced | `anthropic/claude-sonnet-5` | Anthropic: Claude Sonnet 5 | 1000000 | 2026-06-30 | $2.0 | 2 / 4 / 1272 |
| fast | `anthropic/claude-haiku-4.5` | Anthropic: Claude Haiku 4.5 | 200000 | 2025-10-15 | $1.0 | 2 / 35 / 1135 |
| cheap-strong | `deepseek/deepseek-v4-flash-0731` | DeepSeek: DeepSeek V4 Flash 0731 | 1048576 | 2026-07-31 | $0.09 | 2 / 26 / 1251 |
| codex | `openai/gpt-5.6-luna-pro` | OpenAI: GPT-5.6 Luna Pro | 1050000 | 2026-07-09 | $0.1 | 0 / - / - |
| kimi-bulk | `moonshotai/kimi-k3` | MoonshotAI: Kimi K3 | 1048576 | 2026-07-16 | $3.0 | 2 / 1 / 1356 |
| gemini | `google/gemini-3.6-flash` | Google: Gemini 3.6 Flash | 1048576 | 2026-07-21 | $1.5 | 2 / 5 / 1264 |
| glm | `z-ai/glm-5.2` | Z.ai: GLM 5.2 | 1048576 | 2026-06-16 | $0.07 | 2 / 3 / 1264 |

## Rules
1. **Latest first** — run `scripts/model_latest.py` to resolve current models; never pin a version. 
2. **Best-per-task** — cheapest role that does the job; escalate only when reasoning depth is required.
3. **Verify performance** — before adopting a new model, check its benchmark rank/ELO (column above).
4. **Provider of record = OpenRouter** (`OPENROUTER_API_KEY`). Kimi/K3 experiments: 402 → re-pin to OpenRouter, fail loudly.
5. **Local $0** — cascade-2 / qwen3-distilled / nemotron via Tailscale for private, zero-cost bulk; no web tools.

*See docs/model-policy-block.md for the copy injected into every CLAUDE.md/AGENTS.md.*
