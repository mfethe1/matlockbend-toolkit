#!/usr/bin/env python3
"""Benchmark gate for local memory retrieval quality.

Fails fast (exit 1) if lexical or semantic recall falls below thresholds.
"""

from __future__ import annotations

from memory_store import MemoryStore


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


def seed(store: MemoryStore) -> None:
    store.add(id="e1", agent="winnie", kind="note", text="JiraFlow batch2 prospects ready; LinkedIn-first outreach.")
    store.add(id="e2", agent="winnie", kind="rule", text="Never send to GUESS emails; only VERIFIED from first-party sources.")
    store.add(id="e3", agent="macklemore", kind="ops", text="Worker heartbeat verified healthy via /ready endpoint.")
    store.add(id="e4", agent="rosie", kind="trading", text="Schwab API has a zombie position CUSIP 91337M104; manual close needed.")
    store.add(id="e5", agent="rosie", kind="note", text="Follow up tomorrow with verified prospects only.")
    store.add(id="e6", agent="rosie", kind="note", text="It needs legal review before sending.", meta={"subject": "NDA draft"})


def recall_at_k(store: MemoryStore, queries: list[tuple[str, set[str]]], semantic: bool = False, k: int = 5) -> float:
    hits = 0
    for q, expected in queries:
        got = store.search_semantic(q, limit=k) if semantic else store.search_fts(q, limit=k)
        ids = {r.id for r in got}
        if ids.intersection(expected):
            hits += 1
    return hits / len(queries) if queries else 0.0


def main() -> int:
    store = MemoryStore("./memory.db")
    seed(store)

    lexical_recall = recall_at_k(store, LEXICAL_QUERIES, semantic=False, k=5)
    semantic_recall = recall_at_k(store, SEMANTIC_QUERIES, semantic=True, k=5)

    lexical_ok = lexical_recall >= 1.0
    semantic_ok = semantic_recall >= 1.0
    ok = lexical_ok and semantic_ok

    print(f"lexical_recall@5={lexical_recall:.2f} semantic_recall@5={semantic_recall:.2f}")
    print(f"gate={'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
