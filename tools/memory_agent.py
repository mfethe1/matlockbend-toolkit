#!/usr/bin/env python3
"""
Memory Agent — runs when the system is idle using Nemotron 3 Nano (local, $0).

Jobs (rotated per run):
  1. RAPTOR clustering pass — cluster unclustered memories into summaries
  2. Keyword index rebuild — fast grep acceleration
  3. Compact expired memories — lower confidence without deleting
  4. Distill daily markdown files — convert memory/*.md files into memU memories
  5. Hybrid retrieval smoke test — verify search quality

Schedule: Every 3 hours via cron, or on-demand via:
  python3 tools/memory_agent.py --job all
  python3 tools/memory_agent.py --job cluster
  python3 tools/memory_agent.py --job index
  python3 tools/memory_agent.py --job distill
  python3 tools/memory_agent.py --job smoketest

Uses Nemotron 3 Nano for summarization (falls back to qwen2.5:3b if not ready).
Connects to Railway memU Postgres for all DB operations.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [memory-agent] %(levelname)s %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("memory-agent")

MEMU_BASE = os.environ.get("MEMU_API_URL", "https://api-production-86f5.up.railway.app")
MEMU_KEY = os.environ.get("MEMU_API_KEY", "")
DATABASE_URL = os.environ.get("DATABASE_URL", os.environ.get("MEMU_DATABASE_URL", ""))
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
WORKSPACE = Path(os.environ.get("WORKSPACE", "/Users/mfethe/openclaw-shared/workspace"))
MEMORY_DIR = WORKSPACE / "memory"

# Models — prefer Nemotron (local $0), fall back to qwen2.5:3b
def _pick_model() -> str:
    try:
        resp = httpx.get(f"{OLLAMA_URL}/api/tags", timeout=5)
        models = [m["name"] for m in resp.json().get("models", [])]
        for preferred in ["nemotron-3-nano:30b", "qwen2.5:3b"]:
            if preferred in models:
                logger.info(f"Using model: {preferred}")
                return preferred
    except Exception as e:
        logger.warning(f"Ollama unreachable: {e}")
    return "qwen2.5:3b"


# --- Job 1: RAPTOR Clustering ---

async def job_cluster(conn=None) -> dict:
    """Cluster unclustered memories into a 2-level RAPTOR hierarchy."""
    sys.path.insert(0, str(WORKSPACE / "fumemory"))
    from memu.raptor_clusterer import run_raptor_pass

    if conn is None:
        import asyncpg
        conn = await asyncpg.connect(DATABASE_URL)
        close_conn = True
    else:
        close_conn = False

    try:
        logger.info("Starting RAPTOR clustering pass...")
        stats = await run_raptor_pass(conn, agent_scope=None)
        logger.info(f"Clustering complete: {json.dumps(stats)}")
        return stats
    finally:
        if close_conn:
            await conn.close()


# --- Job 2: Keyword Index Rebuild ---

async def job_index(conn=None) -> dict:
    """Rebuild the keyword index for fast grep-style lookups."""
    sys.path.insert(0, str(WORKSPACE / "fumemory"))
    from memu.raptor_clusterer import rebuild_keyword_index

    if conn is None:
        import asyncpg
        conn = await asyncpg.connect(DATABASE_URL)
        close_conn = True
    else:
        close_conn = False

    try:
        logger.info("Rebuilding keyword index...")
        count = await rebuild_keyword_index(conn, limit=500)
        logger.info(f"Indexed keywords for {count} memories")
        return {"memories_indexed": count}
    finally:
        if close_conn:
            await conn.close()


# --- Job 3: Compact Expired ---

async def job_compact(conn=None) -> dict:
    """Soft-compact expired memories (lower confidence, don't delete)."""
    sys.path.insert(0, str(WORKSPACE / "fumemory"))
    from memu.raptor_clusterer import compact_expired_memories

    if conn is None:
        import asyncpg
        conn = await asyncpg.connect(DATABASE_URL)
        close_conn = True
    else:
        close_conn = False

    try:
        logger.info("Compacting expired memories...")
        count = await compact_expired_memories(conn)
        logger.info(f"Compacted {count} expired memories")
        return {"compacted": count}
    finally:
        if close_conn:
            await conn.close()


# --- Job 4: Distill Markdown → memU ---

async def job_distill() -> dict:
    """
    Distill daily memory markdown files into memU memories.
    Finds .md files in memory/ that haven't been ingested yet,
    summarizes them with a local LLM, and upserts to memU.
    """
    model = _pick_model()
    processed = 0
    skipped = 0

    if not MEMORY_DIR.exists():
        logger.warning(f"Memory dir not found: {MEMORY_DIR}")
        return {"processed": 0, "skipped": 0}

    # Find recent .md files (last 7 days)
    import time as _time
    cutoff = _time.time() - (7 * 86400)
    md_files = [
        f for f in sorted(MEMORY_DIR.glob("*.md"))
        if f.stat().st_mtime > cutoff
    ]

    logger.info(f"Found {len(md_files)} recent memory files to check")

    async with httpx.AsyncClient(timeout=60) as client:
        for md_file in md_files:
            content = md_file.read_text(encoding="utf-8", errors="replace")
            if not content.strip() or len(content) < 50:
                skipped += 1
                continue

            # Check if already distilled (search for file reference in memU)
            check_resp = await client.get(
                f"{MEMU_BASE}/search/grep",
                params={"q": md_file.name, "limit": 1},
                headers={"X-API-Key": MEMU_KEY},
                timeout=15,
            )
            if check_resp.status_code == 200:
                existing = check_resp.json().get("results", [])
                if existing:
                    skipped += 1
                    continue

            # Summarize with local model
            try:
                summary_resp = await client.post(
                    f"{OLLAMA_URL}/api/generate",
                    json={
                        "model": model,
                        "prompt": (
                            f"Summarize this agent memory log in 3-5 dense sentences. "
                            f"Capture key decisions, facts, patterns, and failures. "
                            f"Be specific. No filler.\n\n---\n{content[:3000]}\n\nSUMMARY:"
                        ),
                        "stream": False,
                        "options": {"num_predict": 400, "temperature": 0.1},
                    },
                    timeout=90,
                )
                summary = summary_resp.json().get("response", "").strip()
                if not summary:
                    summary = content[:600]
            except Exception as e:
                logger.warning(f"Summarization failed for {md_file.name}: {e}")
                summary = content[:600]

            # Upsert to memU
            upsert_payload = {
                "content": f"[{md_file.name}] {summary}",
                "memory_type": "lesson",
                "agent_id": "memory-agent",
                "metadata": {
                    "source": "markdown-distill",
                    "file": md_file.name,
                    "original_length": len(content),
                    "model_used": model,
                    "quality": {"confidence": "medium"},
                },
                "confidence": 0.7,
            }

            upsert_resp = await client.post(
                f"{MEMU_BASE}/memories",
                json=upsert_payload,
                headers={"X-API-Key": MEMU_KEY},
                timeout=30,
            )

            if upsert_resp.status_code in (200, 201):
                logger.info(f"  ✓ Distilled: {md_file.name}")
                processed += 1
            else:
                logger.warning(f"  ✗ Failed to upsert {md_file.name}: {upsert_resp.status_code}")
                skipped += 1

    logger.info(f"Distillation: {processed} processed, {skipped} skipped")
    return {"processed": processed, "skipped": skipped}


# --- Job 5: Smoke Test ---

async def job_smoketest() -> dict:
    """Quick retrieval quality check — run 3 known queries and verify results look sensible."""
    test_queries = [
        "IssueFlow JiraFlow revenue outreach",
        "BuildBid construction estimate review",
        "memU memory system architecture",
    ]
    results = {}

    async with httpx.AsyncClient(timeout=30) as client:
        for query in test_queries:
            # Test semantic search
            sem_resp = await client.post(
                f"{MEMU_BASE}/api/v1/memu/search",
                json={"query": query, "limit": 3},
                headers={"X-API-Key": MEMU_KEY},
            )

            # Test hybrid search (if endpoint exists)
            hyb_resp = await client.post(
                f"{MEMU_BASE}/search/hybrid",
                json={"query": query, "limit": 3},
                headers={"X-API-Key": MEMU_KEY},
            )

            results[query] = {
                "semantic_count": len(sem_resp.json().get("results", [])) if sem_resp.status_code == 200 else 0,
                "hybrid_available": hyb_resp.status_code == 200,
                "hybrid_count": len(hyb_resp.json().get("results", [])) if hyb_resp.status_code == 200 else 0,
            }
            logger.info(f"  '{query[:40]}': semantic={results[query]['semantic_count']} hybrid_ok={results[query]['hybrid_available']}")

    return results


# --- Main runner ---

async def run_all() -> dict:
    """Run all jobs in sequence. Designed for idle cron execution."""
    t0 = time.time()
    report = {"started_at": datetime.now(timezone.utc).isoformat(), "jobs": {}}

    # Jobs that need DB connection
    if DATABASE_URL:
        try:
            import asyncpg
            conn = await asyncpg.connect(DATABASE_URL)
            try:
                report["jobs"]["cluster"] = await job_cluster(conn)
                report["jobs"]["index"] = await job_index(conn)
                report["jobs"]["compact"] = await job_compact(conn)
            finally:
                await conn.close()
        except ImportError:
            logger.warning("asyncpg not installed — skipping DB jobs. Run: pip install asyncpg")
            report["jobs"]["db_error"] = "asyncpg not available"
        except Exception as e:
            logger.error(f"DB jobs failed: {e}")
            report["jobs"]["db_error"] = str(e)
    else:
        logger.warning("DATABASE_URL not set — skipping cluster/index/compact jobs")
        logger.info("Tip: set DATABASE_URL to Railway Postgres connection string")

    # Distill markdown files (uses HTTP, no direct DB needed)
    try:
        report["jobs"]["distill"] = await job_distill()
    except Exception as e:
        logger.error(f"Distill job failed: {e}")
        report["jobs"]["distill_error"] = str(e)

    # Smoke test
    try:
        report["jobs"]["smoketest"] = await job_smoketest()
    except Exception as e:
        logger.warning(f"Smoke test failed: {e}")
        report["jobs"]["smoketest_error"] = str(e)

    report["duration_s"] = round(time.time() - t0, 1)
    return report


def main():
    parser = argparse.ArgumentParser(description="Memory Agent — idle memory enhancement")
    parser.add_argument(
        "--job",
        choices=["all", "cluster", "index", "compact", "distill", "smoketest"],
        default="all",
    )
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    job_map = {
        "all": run_all,
        "cluster": job_cluster,
        "index": job_index,
        "compact": job_compact,
        "distill": job_distill,
        "smoketest": job_smoketest,
    }

    report = asyncio.run(job_map[args.job]())
    print(json.dumps(report, indent=2, default=str))

    # Summary line for cron output parsing
    if args.job == "all":
        jobs = report.get("jobs", {})
        cluster = jobs.get("cluster", {})
        distill = jobs.get("distill", {})
        print(
            f"\nMEMORY_AGENT_OK | duration={report.get('duration_s')}s"
            f" | clusters={cluster.get('levels', {})}"
            f" | distilled={distill.get('processed', 0)}"
        )


if __name__ == "__main__":
    main()
