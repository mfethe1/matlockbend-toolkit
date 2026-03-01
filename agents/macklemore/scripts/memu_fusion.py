#!/usr/bin/env python3
"""Lightweight memU retrieval fusion prototype.

Implements a practical pattern used by mem0/Letta-style systems:
1) run semantic + keyword lookup,
2) blend with Reciprocal Rank Fusion,
3) gracefully degrade to keyword-only on embedding/LLM pressure.
"""

import json
import os
import random
import sys
import time
import urllib.request
import urllib.parse
from urllib.error import URLError, HTTPError


def get_api_key():
    key = os.environ.get("MEMU_API_KEY") or os.environ.get("MEMU_SHARED_SECRET")
    if key:
        return key

    workspace_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
    try:
        with open(os.path.join(workspace_root, "SECRETS.md"), "r", encoding="utf-8") as f:
            for line in f:
                if "memu_" in line:
                    for w in line.replace("`", " ").split():
                        if w.startswith("memu_"):
                            return w.strip()
    except FileNotFoundError:
        pass

    print("Warning: MEMU_API_KEY not found in environment or SECRETS.md", file=sys.stderr)
    return None


def _sleep_jitter(base):
    # Small random jitter reduces synchronized retries under pressure.
    time.sleep(base + random.uniform(0, 0.25 * base))


def fetch_results(endpoint, payload, key, max_retries=3, timeout=12):
    body = json.dumps(payload).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "X-MemU-Key": key,
    }

    for attempt in range(1, max_retries + 1):
        req = urllib.request.Request(
            endpoint,
            data=body,
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                raw = response.read().decode("utf-8")
                try:
                    res = json.loads(raw) if raw else {}
                except json.JSONDecodeError:
                    print(f"[{endpoint}] invalid JSON response", file=sys.stderr)
                    return []

                if isinstance(res, list):
                    return res
                return res.get("results", res.get("data", []))

        except HTTPError as e:
            code = e.code
            raw = e.read().decode("utf-8", errors="ignore") if e.fp else ""
            if code in (429, 503, 502, 504):
                if attempt < max_retries:
                    retry_after = e.headers.get("Retry-After") if e.headers else None
                    delay = int(retry_after) if retry_after and retry_after.isdigit() else min(2 ** attempt, 6)
                    _sleep_jitter(delay)
                    continue
            if code == 429:
                print(f"[{endpoint}] rate limited (429)", file=sys.stderr)
                raise RuntimeError("rate_limited")
            print(f"[{endpoint}] HTTP {code}: {raw}", file=sys.stderr)
            return []

        except (URLError, TimeoutError) as e:
            if attempt < max_retries:
                _sleep_jitter(min(2 ** attempt, 5))
                continue
            print(f"[{endpoint}] network error: {e}", file=sys.stderr)
            return []

    return []


def _safe_id(doc, fallback_idx):
    if isinstance(doc, dict):
        if doc.get("id") is not None:
            return doc.get("id")
        if doc.get("_id") is not None:
            return doc.get("_id")
        text = (doc.get("content") or doc.get("text") or doc.get("chunk") or "")
        return f"hash:{hash(text)}:{fallback_idx}"
    return f"idx:{fallback_idx}"


def add_rankings(results, scores, docs, weight=1.0, k_constant=60):
    for rank, doc in enumerate(results or []):
        doc_id = _safe_id(doc, rank)
        scores[doc_id] = scores.get(doc_id, 0.0) + weight * (1.0 / (k_constant + rank + 1))
        docs[doc_id] = doc


def main():
    if len(sys.argv) < 2:
        print("Usage: memu_fusion.py <query> [limit=5]", file=sys.stderr)
        sys.exit(1)

    query = sys.argv[1]
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    key = get_api_key()

    if not key:
        print("Error: MEMU_API_KEY not found.", file=sys.stderr)
        sys.exit(1)

    base_url = os.environ.get(
        "MEMU_BASE_URL", "https://api-production-86f5.up-railway.app/api/v1/memu"
    )
    # Correct accidental env typos gracefully.
    base_url = base_url.replace("up-railway", "up.railway")

    # Step 1: run semantic + keyword retrieval in parallel-safe, resilient calls.
    semantic = []
    semantic_ok = True
    try:
        semantic = fetch_results(f"{base_url}/search", {"query": query, "k": limit * 2}, key)
    except RuntimeError:
        semantic_ok = False
        semantic = []
        print("Semantic search degraded due rate limit; continuing with keyword-only fallback", file=sys.stderr)

    keyword = fetch_results(f"{base_url}/search-text", {"query": query, "k": limit * 2}, key)

    # Step 2: Reciprocal Rank Fusion
    scores = {}
    docs = {}
    add_rankings(semantic, scores, docs, weight=1.0)
    kw_weight = 1.2 if not semantic_ok else 1.0  # bias fallback path slightly toward precision
    add_rankings(keyword, scores, docs, weight=kw_weight)

    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)[:limit]
    final_output = []
    for doc_id, score in ranked:
        doc = docs[doc_id]
        if isinstance(doc, dict):
            doc["_rrf_score"] = round(score, 4)
        final_output.append(doc)

    print(json.dumps(final_output, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
