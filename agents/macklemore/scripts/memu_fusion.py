#!/usr/bin/env python3
"""memU Fusion — hybrid retrieval + lightweight cache (productionized).

Implements practical patterns from tiered memory systems:
- dual retrieval path (semantic + keyword), fused with RRF
- resilience with retry/backoff and semantic fallback
- short-lived local result cache for hot repeated queries
- safe normalization + optional key hygiene
"""

import hashlib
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
        return key.strip()

    workspace_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
    for path in [
        os.path.join(workspace_root, ".env"),
        os.path.join(workspace_root, "secrets", "memu.env"),
        os.path.join(os.path.expanduser("~/.config"), "memu.env"),
    ]:
        try:
            with open(path, "r", encoding="utf-8") as f:
                for line in f:
                    if line.startswith("#"):
                        continue
                    if "=" not in line:
                        continue
                    k, v = line.strip().split("=", 1)
                    if k.strip() in ("MEMU_API_KEY", "MEMU_SHARED_SECRET") and v.strip():
                        return v.strip().strip('\"').strip("'")
        except FileNotFoundError:
            pass

    workspace_secrets = os.path.join(workspace_root, "SECRETS.md")
    try:
        with open(workspace_secrets, "r", encoding="utf-8") as f:
            for line in f:
                if "memu_" in line:
                    for w in line.replace("`", " ").split():
                        if w.startswith("memu_"):
                            return w.strip()
    except FileNotFoundError:
        pass

    print("Warning: MEMU_API_KEY not found in environment or SECRETS", file=sys.stderr)
    return None


def cache_file_path():
    root = os.environ.get("MEMU_CACHE_DIR")
    if root:
        return os.path.join(root, "memu_query_cache.json")

    candidates = [
        os.path.expanduser("~/.cache/macklemore/memu_query_cache.json"),
        os.path.expanduser("/tmp/macklemore-memu-query-cache.json"),
    ]
    return candidates[0]


def load_cache(path):
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, dict):
                return data
    except Exception:
        return {}
    return {}


def save_cache(path, cache):
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
    except Exception:
        pass
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(cache, f)
    except Exception:
        pass


def cache_key(query, limit):
    normalized = " ".join(query.lower().strip().split())
    key_src = f"{normalized}|{limit}"
    return hashlib.sha256(key_src.encode("utf-8")).hexdigest()


def get_cached(cache, key):
    ttl = int(os.environ.get("MEMU_QUERY_TTL_SECONDS", "600"))
    if key not in cache:
        return None

    entry = cache[key]
    ts = float(entry.get("ts", 0))
    if time.time() - ts > ttl:
        return None

    return entry.get("results")


def set_cache(cache, key, results):
    cache[key] = {
        "ts": time.time(),
        "results": results,
    }


def _sleep_jitter(base):
    # Reduce synchronized retry storms under shared pressure.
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

        except (URLError, TimeoutError):
            if attempt < max_retries:
                _sleep_jitter(min(2 ** attempt, 5))
                continue
            print(f"[{endpoint}] network error", file=sys.stderr)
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
        "MEMU_BASE_URL", "https://api-production-86f5.up.railway.app/api/v1/memu"
    )
    # Fix common typo in env value.
    base_url = base_url.replace("up-railway", "up.railway")

    cfile = cache_file_path()
    cache = load_cache(cfile)
    key_hash = cache_key(query, limit)
    if cached := get_cached(cache, key_hash):
        print(json.dumps(cached, indent=2, ensure_ascii=False))
        return

    # Step 1: run semantic + keyword retrieval in resilient calls.
    semantic = []
    semantic_ok = True
    try:
        semantic = fetch_results(f"{base_url}/search", {"query": query, "k": limit * 2}, key)
    except RuntimeError:
        semantic_ok = False
        semantic = []
        print("Semantic search degraded due to rate limit; continuing with keyword-only fallback", file=sys.stderr)

    keyword = fetch_results(f"{base_url}/search-text", {"query": query, "k": limit * 2}, key)

    # Step 2: Reciprocal Rank Fusion
    scores = {}
    docs = {}
    add_rankings(semantic, scores, docs, weight=1.0)
    kw_weight = 1.2 if not semantic_ok else 1.0
    add_rankings(keyword, scores, docs, weight=kw_weight)

    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)[:limit]
    final_output = []
    for doc_id, score in ranked:
        doc = docs[doc_id]
        if isinstance(doc, dict):
            doc["_rrf_score"] = round(score, 4)
        final_output.append(doc)

    set_cache(cache, key_hash, final_output)
    save_cache(cache, cfile)

    print(json.dumps(final_output, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
