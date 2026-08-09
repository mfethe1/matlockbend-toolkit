#!/usr/bin/env python3
"""
model_latest.py — Dynamic model resolver + benchmark verification (SSOT driver).

Pulls the LIVE model catalog from OpenRouter (/api/v1/models), resolves the
latest stable model for each ROLE, and reports OpenRouter's native benchmark
data (ELO / rank) as the performance-verification signal.

Single source of truth for model versions: run this, it regenerates
docs/MODEL_CATALOG.md. NEVER hardcode a model version in any doc.

Usage:
    python3 scripts/model_latest.py [--json] [--write]
      --json     print a compact JSON row per resolved model
      --write    regenerate docs/MODEL_CATALOG.md from the live resolution
      (default)  human-readable resolve table (this is the "pin to API pull"
                 mechanism — points at LATEST, never a stale version)

Requires: OPENROUTER_API_KEY in env (optional but recommended; list works w/o it).
No third-party deps (stdlib only).
"""
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

# ---- role -> family resolvers ---------------------------------------------
# Each maps a role to (id_substring, exclude_substrings). "Latest" = max created,
# skipping aliases/free/batch/extended variants.
ROLES = {
    "frontier":     ("anthropic/claude-opus",        (":batch", ":free", "-fast")),
    "balanced":     ("anthropic/claude-sonnet",      (":batch", ":free")),
    "fast":         ("anthropic/claude-haiku",       (":batch", ":free")),
    "cheap-strong": ("deepseek/deepseek-v4",         (":batch", ":free", "-latest")),
    "codex":        ("openai/gpt-",                  (":batch", ":free", ":mini-")),
    "kimi-bulk":    ("moonshotai/kimi",              (":batch", ":free")),
    "gemini":       ("google/gemini",                (":batch", ":free")),
    "glm":          ("z-ai/glm",                     (":batch", ":free")),
}

OR_MODELS_URL = "https://openrouter.ai/api/v1/models"


def fetch_models():
    req = urllib.request.Request(OR_MODELS_URL, headers={
        "Authorization": f"Bearer {os.environ.get('OPENROUTER_API_KEY','')}",
        "User-Agent": "protelynx-model-latest/1.0",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["data"]


def bench_signal(bench):
    """Collapse OpenRouter's nested benchmarks dict -> (count, best_rank, avg_elo)."""
    if not bench:
        return (0, None, None)
    entries = [e for lst in bench.values() for e in lst if isinstance(e, dict)]
    ranks = [e.get("rank") for e in entries if e.get("rank") is not None]
    elos = [e.get("elo") for e in entries if e.get("elo") is not None]
    return (len(set(bench)), min(ranks) if ranks else None,
            round(sum(elos) / len(elos)) if elos else None)


def resolve(role, sub, excls, models):
    cands = [
        m for m in models
        if sub in m["id"] and not m["id"].startswith("~")
        and not any(x in m["id"] for x in excls)
    ]
    if not cands:
        return None
    m = max(cands, key=lambda x: x.get("created") or 0)
    p = m.get("pricing") or {}
    pcost = round(float(p.get("prompt") or 0) * 1e6, 3)  # $/1M prompt tokens (OpenRouter lists per-token)
    nbench, best_rank, avg_elo = bench_signal(m.get("benchmarks"))
    return {
        "role": role,
        "model": m["id"],
        "name": m.get("name"),
        "ctx": m.get("context_length"),
        "created": datetime.fromtimestamp(m["created"], tz=timezone.utc).strftime("%Y-%m-%d")
                  if m.get("created") else "?",
        "price_per_1M": round(pcost, 3),
        # performance verification via native OpenRouter benchmarks
        "benchmark_categories": nbench,
        "benchmark_best_rank": best_rank,
        "benchmark_avg_elo": avg_elo,
    }


def main():
    write = "--write" in sys.argv
    as_json = "--json" in sys.argv
    models = fetch_models()
    rows = [r for r in (resolve(role, *spec, models) for role, spec in ROLES.items()) if r]

    if write:
        render_catalog(rows)
        print(f"[model-latest] WROTE docs/MODEL_CATALOG.md from {len(models)} live models.")
        return
    if as_json:
        for r in rows:
            print(json.dumps(r))
        return
    # human table
    w = "{role:<12} {model:<42} {ctx:>9} {created:<12} ${p:>7}/1M  bench:{bc} ranks<={br} avgElo={ae}"
    print(f"Resolved against {len(models)} live OpenRouter models ({(datetime.now(tz=timezone.utc)).strftime('%Y-%m-%d')})")
    print("=" * 120)
    for r in rows:
        br = r["benchmark_best_rank"] if r["benchmark_best_rank"] is not None else "-"
        print(w.format(role=r["role"], model=r["model"], ctx=r["ctx"], created=r["created"],
                       p=r["price_per_1M"], bc=r["benchmark_categories"], br=br,
                       ae=r["benchmark_avg_elo"] if r["benchmark_avg_elo"] is not None else "-"))
    print()
    print("Re-run with --write to regenerate docs/MODEL_CATALOG.md from this output.")


def render_catalog(rows):
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.normpath(os.path.join(here, "..", "docs", "MODEL_CATALOG.md"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    gen = datetime.now(tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# Model Catalog — SINGLE SOURCE OF TRUTH (SSOT)",
        "",
        "> **GENERATED.** Do not hand-edit. Regenerate with: `python3 scripts/model_latest.py --write`.",
        f"> Pulled live from OpenRouter `/api/v1/models` on {gen}.",
        "> Governance docs + CLAUDE.md files reference ROLES below — never a hardcoded version.",
        "",
        "## Roles → latest model (auto-resolved)",
        "",
        "| Role | Latest model | Name | Context | Released | $/1M prompt | Bench (cats / best rank / avg ELO) |",
        "|------|--------------|------|---------|----------|-------------|--------------------------------------|",
    ]
    for r in rows:
        br = r["benchmark_best_rank"] if r["benchmark_best_rank"] is not None else "-"
        ae = r["benchmark_avg_elo"] if r["benchmark_avg_elo"] is not None else "-"
        lines.append(
            f"| {r['role']} | `{r['model']}` | {r['name']} | {r['ctx']} | {r['created']} | "
            f"${r['price_per_1M']} | {r['benchmark_categories']} / {br} / {ae} |"
        )
    lines += [
        "",
        "## Rules",
        "1. **Latest first** — run `scripts/model_latest.py` to resolve current models; never pin a version. ",
        "2. **Best-per-task** — cheapest role that does the job; escalate only when reasoning depth is required.",
        "3. **Verify performance** — before adopting a new model, check its benchmark rank/ELO (column above).",
        "4. **Provider of record = OpenRouter** (`OPENROUTER_API_KEY`). Kimi/K3 experiments: 402 → re-pin to OpenRouter, fail loudly.",
        "5. **Local $0** — cascade-2 / qwen3-distilled / nemotron via Tailscale for private, zero-cost bulk; no web tools.",
        "",
        "*See docs/model-policy-block.md for the copy injected into every CLAUDE.md/AGENTS.md.*",
    ]
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # fail loudly; never silently no-op
        sys.stderr.write(f"[model-latest] FAILED: {e}\n")
        sys.exit(1)