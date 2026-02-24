#!/usr/bin/env python3
"""Benchmark gate for local memory retrieval quality.

Fails fast (exit 1) if lexical/semantic/hybrid quality falls below thresholds.
Adds MRR@k so we catch ranking regressions (not just hit/miss recall).
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from memory_store import MemoryStore

DELTA_EPS = 1e-6

# Provider-aware regression tolerances reduce noisy fails when embeddings come from
# different models/providers (local deterministic vs remote APIs).
PROVIDER_PAIR_DELTA_TOLERANCE = {
    # same provider: essentially no drop allowed (floating-point noise only)
    ("local", "local"): 1e-6,
    ("openai", "openai"): 1e-6,
    ("voyage", "voyage"): 1e-6,
    # provider swaps: allow small expected drift
    ("local", "openai"): 0.08,
    ("openai", "local"): 0.08,
    ("local", "voyage"): 0.08,
    ("voyage", "local"): 0.08,
    ("openai", "voyage"): 0.05,
    ("voyage", "openai"): 0.05,
}


LEXICAL_QUERIES = [
    ("LinkedIn", {"e1"}),
    ("VERIFIED", {"e2"}),
    ("/ready", {"e3"}),
    ("CUSIP 91337M104", {"e4"}),
    ("tomorrow", {"e5"}),
    ("NDA draft", {"e6"}),
]

SEMANTIC_QUERIES = [
    ("manual position close needed", {"e4"}),
    ("first-party validated contacts", {"e2"}),
    ("legal approval required", {"e6"}),
]

HYBRID_QUERIES = [
    ("verified follow up tomorrow", {"e5", "e2"}),
    ("zombie close CUSIP", {"e4"}),
    ("ready heartbeat worker", {"e3"}),
]


def seed(store: MemoryStore) -> None:
    store.add(id="e1", agent="winnie", kind="note", text="JiraFlow batch2 prospects ready; LinkedIn-first outreach.")
    store.add(id="e2", agent="winnie", kind="rule", text="Never send to GUESS emails; only VERIFIED from first-party sources.")
    store.add(id="e3", agent="macklemore", kind="ops", text="Worker heartbeat verified healthy via /ready endpoint.")
    store.add(id="e4", agent="rosie", kind="trading", text="Schwab API has a zombie position CUSIP 91337M104; manual close needed.")
    store.add(id="e5", agent="rosie", kind="note", text="Follow up tomorrow with verified prospects only.")
    store.add(id="e6", agent="rosie", kind="note", text="It needs legal review before sending.", meta={"subject": "NDA draft"})


def _search_ids(store: MemoryStore, query: str, mode: str, k: int) -> list[str]:
    if mode == "semantic":
        got = store.search_semantic(query, limit=k)
    elif mode == "hybrid":
        got = store.search_hybrid(query, limit=k)
    else:
        got = store.search_fts(query, limit=k)
    return [r.id for r in got]


def recall_at_k(store: MemoryStore, queries: list[tuple[str, set[str]]], mode: str = "lexical", k: int = 5) -> float:
    hits = 0
    for q, expected in queries:
        ids = set(_search_ids(store, q, mode=mode, k=k))
        if ids.intersection(expected):
            hits += 1
    return hits / len(queries) if queries else 0.0


def mrr_at_k(store: MemoryStore, queries: list[tuple[str, set[str]]], mode: str = "lexical", k: int = 5) -> float:
    rr_total = 0.0
    for q, expected in queries:
        ids = _search_ids(store, q, mode=mode, k=k)
        rr = 0.0
        for idx, doc_id in enumerate(ids, start=1):
            if doc_id in expected:
                rr = 1.0 / idx
                break
        rr_total += rr
    return rr_total / len(queries) if queries else 0.0


def _write_snapshot(payload: dict) -> Path:
    out_dir = Path(__file__).resolve().parent / "benchmark_snapshots"
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    snap_path = out_dir / f"benchmark_gate_{ts}.json"
    snap_path.write_text(json.dumps(payload, indent=2) + "\n")
    latest_path = out_dir / "latest.json"
    latest_path.write_text(json.dumps(payload, indent=2) + "\n")
    return snap_path


def _compute_regressions_for_latest() -> tuple[list[str], float, str, str]:
    snap_dir = Path(__file__).resolve().parent / "benchmark_snapshots"
    snaps = sorted(snap_dir.glob("benchmark_gate_*.json"))
    if len(snaps) < 2:
        return [], DELTA_EPS, "unknown", "unknown"
    prev = json.loads(snaps[-2].read_text())
    curr = json.loads(snaps[-1].read_text())
    prev_provider = str(prev.get("embedding_provider", "unknown"))
    curr_provider = str(curr.get("embedding_provider", "unknown"))
    tolerance = PROVIDER_PAIR_DELTA_TOLERANCE.get((prev_provider, curr_provider), DELTA_EPS)

    prev_m = prev.get("metrics", {})
    curr_m = curr.get("metrics", {})
    regressions: list[str] = []
    for key in ["lexical_recall", "semantic_recall", "hybrid_recall", "lexical_mrr", "semantic_mrr", "hybrid_mrr"]:
        p = float(prev_m.get(key, 0.0))
        c = float(curr_m.get(key, 0.0))
        if (c - p) < -tolerance:
            regressions.append(key)
    return regressions, tolerance, prev_provider, curr_provider


def main() -> int:
    store = MemoryStore("./memory.db")
    seed(store)

    lexical_recall = recall_at_k(store, LEXICAL_QUERIES, mode="lexical", k=5)
    semantic_recall = recall_at_k(store, SEMANTIC_QUERIES, mode="semantic", k=5)
    hybrid_recall = recall_at_k(store, HYBRID_QUERIES, mode="hybrid", k=5)

    lexical_mrr = mrr_at_k(store, LEXICAL_QUERIES, mode="lexical", k=5)
    semantic_mrr = mrr_at_k(store, SEMANTIC_QUERIES, mode="semantic", k=5)
    hybrid_mrr = mrr_at_k(store, HYBRID_QUERIES, mode="hybrid", k=5)

    embed_provider = store.embedding_provider
    semantic_enabled = embed_provider != "none"

    lexical_ok = lexical_recall >= 1.0 and lexical_mrr >= 0.80
    semantic_ok = (semantic_recall >= 1.0 and semantic_mrr >= 0.50) if semantic_enabled else True
    hybrid_ok = (hybrid_recall >= 1.0 and hybrid_mrr >= 0.80) if semantic_enabled else True
    ok = lexical_ok and semantic_ok and hybrid_ok

    payload = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "k": 5,
        "embedding_provider": embed_provider,
        "semantic_enabled": semantic_enabled,
        "metrics": {
            "lexical_recall": lexical_recall,
            "semantic_recall": semantic_recall,
            "hybrid_recall": hybrid_recall,
            "lexical_mrr": lexical_mrr,
            "semantic_mrr": semantic_mrr,
            "hybrid_mrr": hybrid_mrr,
        },
        "thresholds": {
            "lexical": {"recall_min": 1.0, "mrr_min": 0.80},
            "semantic": ({"recall_min": 1.0, "mrr_min": 0.50} if semantic_enabled else {"skipped": True}),
            "hybrid": ({"recall_min": 1.0, "mrr_min": 0.80} if semantic_enabled else {"skipped": True}),
        },
    }
    snapshot = _write_snapshot(payload)
    regressions, trend_tolerance, prev_provider, curr_provider = _compute_regressions_for_latest()
    trend_ok = len(regressions) == 0
    gate_ok = ok and trend_ok
    payload["trend_regressions"] = regressions
    payload["trend_tolerance"] = trend_tolerance
    payload["trend_provider_pair"] = f"{prev_provider}->{curr_provider}"
    payload["gate"] = "PASS" if gate_ok else "FAIL"
    snapshot.write_text(json.dumps(payload, indent=2) + "\n")
    (snapshot.parent / "latest.json").write_text(json.dumps(payload, indent=2) + "\n")

    print(
        f"lexical_recall@5={lexical_recall:.2f} semantic_recall@5={semantic_recall:.2f} hybrid_recall@5={hybrid_recall:.2f}"
    )
    print(f"lexical_mrr@5={lexical_mrr:.2f} semantic_mrr@5={semantic_mrr:.2f} hybrid_mrr@5={hybrid_mrr:.2f}")
    print(f"provider={embed_provider} semantic_enabled={semantic_enabled}")
    print(f"trend_regressions={','.join(regressions) if regressions else 'none'}")
    print(f"trend_tolerance={trend_tolerance:.6f} pair={prev_provider}->{curr_provider}")
    print(f"snapshot={snapshot}")
    print(f"gate={'PASS' if gate_ok else 'FAIL'}")
    return 0 if gate_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
