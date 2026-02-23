"""micro_eval.py

Tiny, local-only sanity check for retrieval quality.

Not a real benchmark yet — just a harness we can grow into a mini-suite
inspired by MemoryAgentBench.

Run:
  python micro_eval.py
"""

from __future__ import annotations

from memory_store import MemoryStore


def main() -> None:
    store = MemoryStore("./memory.db")

    # Seed a small corpus (idempotent because add uses insert-or-replace)
    store.add(id="e1", agent="winnie", kind="note", text="JiraFlow batch2 prospects ready; LinkedIn-first outreach.")
    store.add(id="e2", agent="winnie", kind="rule", text="Never send to GUESS emails; only VERIFIED from first-party sources.")
    store.add(id="e3", agent="macklemore", kind="ops", text="Worker heartbeat verified healthy via /ready endpoint.")
    store.add(id="e4", agent="rosie", kind="trading", text="Schwab API has a zombie position CUSIP 91337M104; manual close needed.")
    store.add(id="e5", agent="rosie", kind="note", text="Follow up tomorrow with verified prospects only.")
    store.add(id="e6", agent="rosie", kind="note", text="It needs legal review before sending.", meta={"subject": "NDA draft"})

    queries = [
        ("LinkedIn", {"e1"}),
        ("VERIFIED", {"e2"}),
        ("/ready", {"e3"}),
        ("CUSIP 91337M104", {"e4"}),
        ("tomorrow", {"e5"}),
        ("NDA draft", {"e6"}),
    ]

    print("== micro-eval: lexical (FTS/LIKE) ==")
    for q, expected in queries:
        got = store.search_fts(q, limit=5)
        got_ids = [r.id for r in got]
        hit = any(i in expected for i in got_ids)
        print(f"fts query={q!r} hit={hit} got={got_ids}")

    semantic_queries = [
        ("manual position close needed", {"e4"}),
        ("first-party validated contacts", {"e2"}),
        ("legal approval required", {"e6"}),
    ]
    print("== micro-eval: semantic (local hash-embeddings) ==")
    for q, expected in semantic_queries:
        got = store.search_semantic(q, limit=5)
        got_ids = [r.id for r in got]
        hit = any(i in expected for i in got_ids)
        print(f"sem query={q!r} hit={hit} got={got_ids}")

    hybrid_queries = [
        ("verified contacts legal review tomorrow", {"e2", "e5", "e6"}),
        ("heartbeat ready endpoint healthy", {"e3"}),
    ]
    print("== micro-eval: hybrid (RRF lexical+semantic) ==")
    for q, expected in hybrid_queries:
        got = store.search_hybrid(q, limit=5)
        got_ids = [r.id for r in got]
        hit = any(i in expected for i in got_ids)
        print(f"hyb query={q!r} hit={hit} got={got_ids}")

    print("== embedding telemetry ==")
    print(store.get_embedding_stats())


if __name__ == "__main__":
    main()
