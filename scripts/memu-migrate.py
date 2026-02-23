#!/usr/bin/env python3
"""
memU Migration Script — Chunks markdown files into semantic memories with embeddings.

Usage:
    python3 memu-migrate.py                    # Migrate all default files
    python3 memu-migrate.py --file memory/2026-02-15.md
    python3 memu-migrate.py --search "JiraFlow outreach status"
    python3 memu-migrate.py --dry-run          # Preview chunks without uploading

Requires: OPENAI_API_KEY env var for embeddings
"""

import os
import sys
import json
import hashlib
import re
import argparse
from datetime import datetime
from pathlib import Path

try:
    import httpx
except ImportError:
    import subprocess
    subprocess.run([sys.executable, "-m", "pip", "install", "httpx", "-q"])
    import httpx

MEMU_BASE = os.environ.get("MEMU_BASE_URL", "https://api-production-86f5.up.railway.app").rstrip("/") + "/api/v1/memu"
MEMU_API_KEY = os.environ.get("MEMU_API_KEY", os.environ.get("MEMU_SHARED_SECRET", ""))
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
WORKSPACE = Path(__file__).parent.parent
EMBED_MODEL = "text-embedding-3-small"  # 1536 dims for OpenAI
EMBED_DIMS = 1536
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", os.environ.get("GOOGLE_AI_API_KEY", ""))
USE_GEMINI = True  # Gemini embedding is free tier

# Files to migrate (relative to workspace)
DEFAULT_FILES = [
    "memory/2026-02-15.md",
    "memory/2026-02-14.md",
    "memory/2026-02-13.md",
    "memory/2026-02-12.md",
    "memory/2026-02-11.md",
]

# Categories for smart tagging
CATEGORY_PATTERNS = {
    "outreach": r"outreach|email|send|prospect|cold|follow.?up",
    "infrastructure": r"deploy|railway|docker|redis|postgres|memU|server|api",
    "ios": r"ios|swift|xcode|talon|iphone|node.*app",
    "trading": r"trad|option|stock|market|portfolio|scanner",
    "security": r"security|auth|token|key|ssl|tls|password",
    "coordination": r"agent|cron|heartbeat|winnie|rosie|lenny|macklemore",
    "jiraflow": r"jiraflow|issueflow|jira|ticket|pr|github",
    "decision": r"decision|decided|chose|approved|rejected|parked",
}


def chunk_markdown(text: str, source_file: str, max_chunk_size: int = 1500) -> list[dict]:
    """Split markdown into semantic chunks based on headers and paragraphs."""
    chunks = []
    current_section = ""
    current_content = []
    current_size = 0

    lines = text.split("\n")

    for line in lines:
        # New section on headers
        if re.match(r"^#{1,3}\s", line):
            # Flush current chunk
            if current_content:
                chunk_text = "\n".join(current_content).strip()
                if chunk_text and len(chunk_text) > 50:  # Skip tiny chunks
                    chunks.append({
                        "content": chunk_text,
                        "section": current_section,
                        "source": source_file,
                    })
            current_section = line.strip("# ").strip()
            current_content = [line]
            current_size = len(line)
        else:
            current_content.append(line)
            current_size += len(line)

            # Split if too large
            if current_size > max_chunk_size:
                chunk_text = "\n".join(current_content).strip()
                if chunk_text and len(chunk_text) > 50:
                    chunks.append({
                        "content": chunk_text,
                        "section": current_section,
                        "source": source_file,
                    })
                current_content = []
                current_size = 0

    # Flush remainder
    if current_content:
        chunk_text = "\n".join(current_content).strip()
        if chunk_text and len(chunk_text) > 50:
            chunks.append({
                "content": chunk_text,
                "section": current_section,
                "source": source_file,
            })

    return chunks


def categorize_chunk(content: str) -> list[str]:
    """Auto-tag a chunk based on content patterns."""
    tags = []
    lower = content.lower()
    for category, pattern in CATEGORY_PATTERNS.items():
        if re.search(pattern, lower):
            tags.append(category)
    return tags or ["general"]


def memu_request(method: str, endpoint: str, payload: dict | None = None) -> httpx.Response:
    """Call memU with header fallback for auth compatibility."""
    if not MEMU_API_KEY:
        raise RuntimeError("MEMU_API_KEY or MEMU_SHARED_SECRET is required for memU writes/search")

    url = f"{MEMU_BASE}{endpoint}"
    headers_to_try = ["X-MemU-Key", "X-API-Key"]
    last_resp = None

    with httpx.Client(timeout=15) as client:
        for header in headers_to_try:
            headers = {header: MEMU_API_KEY, "Content-Type": "application/json"}
            resp = client.request(method, url, headers=headers, json=payload)
            if resp.status_code < 400:
                return resp
            last_resp = resp
            if resp.status_code not in (401, 403):
                return resp

    assert last_resp is not None
    return last_resp


def get_embeddings(texts: list[str]) -> list[list[float]]:
    """Get embeddings — tries Gemini first (free), falls back to OpenAI."""
    import time
    
    if USE_GEMINI and GEMINI_API_KEY:
        return get_embeddings_gemini(texts)
    
    if not OPENAI_API_KEY:
        print("ERROR: No embedding API key. Set GEMINI_API_KEY or OPENAI_API_KEY.")
        sys.exit(1)

    for attempt in range(5):
        resp = httpx.post(
            "https://api.openai.com/v1/embeddings",
            headers={"Authorization": f"Bearer {OPENAI_API_KEY}"},
            json={"input": texts, "model": EMBED_MODEL},
            timeout=30,
        )
        if resp.status_code == 429:
            wait = min(2 ** attempt * 2, 30)
            print(f"    ⏳ Rate limited, waiting {wait}s...")
            time.sleep(wait)
            continue
        resp.raise_for_status()
        data = resp.json()
        return [item["embedding"] for item in data["data"]]
    
    raise Exception("Failed after 5 retries")


def get_embeddings_gemini(texts: list[str]) -> list[list[float]]:
    """Get embeddings from Gemini API (free tier)."""
    import time
    embeddings = []
    # Gemini embeds one at a time (or use batchEmbedContents)
    for i, text in enumerate(texts):
        for attempt in range(3):
            resp = httpx.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/gemini-embedding-001:embedContent?key={GEMINI_API_KEY}",
                json={
                    "model": "models/gemini-embedding-001",
                    "content": {"parts": [{"text": text[:2048]}]},  # Gemini limit
                    "outputDimensionality": EMBED_DIMS,
                },
                timeout=15,
            )
            if resp.status_code == 429:
                time.sleep(2 ** attempt)
                continue
            resp.raise_for_status()
            data = resp.json()
            emb = data.get("embedding", {}).get("values", [])
            embeddings.append(emb)
            break
        else:
            raise Exception(f"Gemini embedding failed for text {i}")
        # Small delay to avoid rate limits
        if i > 0 and i % 10 == 0:
            time.sleep(1)
    return embeddings


def upload_to_memu(chunk: dict, embedding: list[float], agent_id: str = "shared") -> dict:
    """Upload a chunk to memU."""
    key = hashlib.sha256(chunk["content"][:200].encode()).hexdigest()[:16]
    source_short = Path(chunk["source"]).stem

    payload = {
        "agent_id": agent_id,
        "namespace": "knowledge",
        "key": f"{source_short}-{key}",
        "content": chunk["content"],
        "embedding": embedding,
        "metadata": {
            "source_file": chunk["source"],
            "section": chunk["section"],
            "tags": categorize_chunk(chunk["content"]),
            "migrated_at": datetime.utcnow().isoformat(),
            "char_count": len(chunk["content"]),
        },
    }

    resp = memu_request("PUT", "/memories", payload)
    if resp.status_code >= 400:
        raise RuntimeError(f"memU PUT /memories failed ({resp.status_code}): {resp.text[:220]}")
    return resp.json()


def search_memu(query: str, limit: int = 5) -> list:
    """Search memU with a text query (embeds the query first)."""
    embeddings = get_embeddings([query])
    resp = memu_request(
        "POST",
        "/search",
        {"query_embedding": embeddings[0], "limit": limit, "min_similarity": 0.3},
    )
    if resp.status_code >= 400:
        raise RuntimeError(f"memU POST /search failed ({resp.status_code}): {resp.text[:220]}")
    return resp.json().get("results", [])


def migrate_file(filepath: str, dry_run: bool = False, agent_id: str = "shared"):
    """Chunk and upload a single file."""
    full_path = WORKSPACE / filepath
    if not full_path.exists():
        print(f"  SKIP: {filepath} (not found)")
        return 0

    text = full_path.read_text()
    chunks = chunk_markdown(text, filepath)
    print(f"  {filepath}: {len(chunks)} chunks")

    if dry_run:
        for i, chunk in enumerate(chunks):
            tags = categorize_chunk(chunk["content"])
            preview = chunk["content"][:80].replace("\n", " ")
            print(f"    [{i+1}] ({len(chunk['content'])} chars) [{', '.join(tags)}] {preview}...")
        return len(chunks)

    # Batch embed
    texts = [c["content"] for c in chunks]
    batch_size = 20
    total_uploaded = 0

    for i in range(0, len(texts), batch_size):
        batch_texts = texts[i:i+batch_size]
        batch_chunks = chunks[i:i+batch_size]
        embeddings = get_embeddings(batch_texts)

        for chunk, embedding in zip(batch_chunks, embeddings):
            try:
                result = upload_to_memu(chunk, embedding, agent_id)
                total_uploaded += 1
                preview = chunk["content"][:60].replace("\n", " ")
                print(f"    ✅ {preview}...")
            except Exception as e:
                print(f"    ❌ Error: {e}")

    return total_uploaded


def main():
    parser = argparse.ArgumentParser(description="Migrate markdown files to memU")
    parser.add_argument("--file", help="Specific file to migrate (relative to workspace)")
    parser.add_argument("--search", help="Search memU with a query")
    parser.add_argument("--dry-run", action="store_true", help="Preview chunks without uploading")
    parser.add_argument("--agent", default="shared", help="Agent ID for the memories")
    args = parser.parse_args()

    if args.search:
        print(f"\n🔍 Searching memU for: '{args.search}'\n")
        results = search_memu(args.search)
        if not results:
            print("  No results found.")
        for r in results:
            sim = r.get("similarity", 0)
            content = r.get("content", "")[:120].replace("\n", " ")
            source = r.get("metadata", {}).get("source_file", "?")
            tags = r.get("metadata", {}).get("tags", [])
            print(f"  [{sim:.3f}] [{source}] [{', '.join(tags)}] {content}...")
        return

    files = [args.file] if args.file else DEFAULT_FILES
    mode = "DRY RUN" if args.dry_run else "MIGRATING"
    print(f"\n📦 memU Migration — {mode}")
    print(f"   Files: {len(files)}")
    print(f"   Agent: {args.agent}")
    embed_engine = "gemini-embedding-001" if (USE_GEMINI and GEMINI_API_KEY) else EMBED_MODEL
    print(f"   Embed model: {embed_engine}\n")

    total = 0
    for f in files:
        total += migrate_file(f, dry_run=args.dry_run, agent_id=args.agent)

    print(f"\n{'Would upload' if args.dry_run else 'Uploaded'}: {total} chunks to memU\n")


if __name__ == "__main__":
    main()
