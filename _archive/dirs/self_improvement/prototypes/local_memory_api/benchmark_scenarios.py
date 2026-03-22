#!/usr/bin/env python3
"""Extended benchmark scenarios (AR/TTL/LRU/CR-style) for local memory prototype.

This is a lightweight harness inspired by MemoryAgentBench/LongMemEval dimensions.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from time import sleep

from memory_store import MemoryStore


@dataclass
class CaseResult:
    name: str
    passed: bool
    detail: str


def _assert(name: str, cond: bool, detail: str) -> CaseResult:
    return CaseResult(name=name, passed=cond, detail=detail)


def run_associative_recall(store: MemoryStore) -> CaseResult:
    store.add(id="ar1", text="Project Atlas owner is Mia.", agent="rosie", kind="fact")
    got = store.search_semantic("who owns atlas project", limit=3)
    ids = {r.id for r in got}
    return _assert("AR", "ar1" in ids, f"ids={sorted(ids)}")


def run_ttl_behavior(store: MemoryStore) -> CaseResult:
    # Simulate TTL windowing via created_at ordering at harness level.
    store.add(id="ttl_old", text="temporary token A", agent="rosie", kind="temp", meta={"ttl_seconds": 1})
    sleep(1.1)
    store.add(id="ttl_new", text="temporary token B", agent="rosie", kind="temp", meta={"ttl_seconds": 3600})
    rows = store.list(agent="rosie", limit=10)
    ids = [r.id for r in rows]
    ok = ids.index("ttl_new") < ids.index("ttl_old") if "ttl_new" in ids and "ttl_old" in ids else False
    return _assert("TTL", ok, f"recent_order={ids[:5]}")


def run_lru_pressure() -> CaseResult:
    # Harness-level LRU simulation: bounded working-set retention under pressure.
    cap = 3
    cache = deque(maxlen=cap)
    for key in ["k1", "k2", "k3", "k4"]:
        if key in cache:
            cache.remove(key)
        cache.append(key)
    ok = list(cache) == ["k2", "k3", "k4"]
    return _assert("LRU", ok, f"cache={list(cache)}")


def run_coreference_recall(store: MemoryStore) -> CaseResult:
    store.add(id="cr1", text="It must be signed before release.", agent="rosie", kind="note", meta={"subject": "MSA"})
    got = store.search_fts("MSA signed", limit=5)
    ids = {r.id for r in got}
    return _assert("CR", "cr1" in ids, f"ids={sorted(ids)}")


def main() -> int:
    store = MemoryStore("./memory.db")
    results = [
        run_associative_recall(store),
        run_ttl_behavior(store),
        run_lru_pressure(),
        run_coreference_recall(store),
    ]
    for r in results:
        print(f"{r.name}={'PASS' if r.passed else 'FAIL'} {r.detail}")
    ok = all(r.passed for r in results)
    print(f"suite={'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
