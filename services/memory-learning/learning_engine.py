#!/usr/bin/env python3
"""
Continuous Learning Engine — Phase 1

Extracts learnings from agent sessions and stores them in memU.
Cross-gateway compatible: runs as HTTP service or CLI tool.

Architecture:
  Session text → Extract facts/decisions/learnings → Score → Store in memU → Propagate via NATS

Uses Agno patterns for memory extraction + our memU backend for storage.
"""
from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from typing import Any, Optional

# memU connection
MEMU_BASE = os.getenv("MEMU_BASE_URL", "https://api-production-86f5.up.railway.app")
MEMU_KEY = os.getenv("MEMU_API_KEY", "")

# For key resolution fallback
KEY_PATHS = [
    os.path.expanduser("~/.openclaw/secrets/memu_api_key"),
    os.path.expanduser("~/.openclaw/secrets/jiraflow_api_key"),
]


def _resolve_key() -> str:
    if MEMU_KEY:
        return MEMU_KEY
    for p in KEY_PATHS:
        try:
            return open(p).read().strip()
        except FileNotFoundError:
            continue
    return ""


@dataclass
class Memory:
    content: str
    agent: str
    kind: str  # fact, decision, learning, skill, preference
    confidence: float = 0.8
    tags: list[str] = field(default_factory=list)
    meta: dict[str, Any] = field(default_factory=dict)
    source_session: str = ""
    timestamp: float = field(default_factory=time.time)


@dataclass
class ExtractionResult:
    memories: list[Memory]
    raw_count: int = 0
    stored_count: int = 0


def extract_via_llm_if_available(text: str, agent: str, session_id: str = "") -> list[Memory] | None:
    """Try LLM extraction first. Returns None if LLM unavailable."""
    try:
        from llm_extractor import extract_via_llm, is_ollama_available
        if not is_ollama_available():
            return None
        raw = extract_via_llm(text, agent)
        if not raw:
            return None
        memories = []
        for item in raw:
            content = item.get("content", "")
            if len(content) < 15:
                continue
            memories.append(Memory(
                content=content,
                agent=agent,
                kind=item.get("kind", "fact"),
                confidence=float(item.get("confidence", 0.7)),
                tags=item.get("tags", [agent]),
                source_session=session_id,
            ))
        return memories if memories else None
    except Exception:
        return None


def extract_learnings_from_text(text: str, agent: str, session_id: str = "") -> list[Memory]:
    """
    Extract structured learnings from session/conversation text.
    Uses pattern matching for speed; can be upgraded to LLM extraction later.
    """
    memories: list[Memory] = []

    # Pattern: "Lesson learned: ..." or "Key insight: ..."
    for pattern, kind in [
        (r"(?:lesson learned|learned that|key insight|takeaway)[:\s]+(.+?)(?:\n|$)", "learning"),
        (r"(?:decided to|decision:|chose to|went with)[:\s]+(.+?)(?:\n|$)", "decision"),
        (r"(?:fixed|resolved|patched|hardened)[:\s]+(.+?)(?:\n|$)", "skill"),
        (r"(?:user prefers|preference:|michael wants)[:\s]+(.+?)(?:\n|$)", "preference"),
        (r"(?:found that|discovered|confirmed)[:\s]+(.+?)(?:\n|$)", "fact"),
    ]:
        for m in re.finditer(pattern, text, re.IGNORECASE):
            content = m.group(1).strip()
            if len(content) > 20:  # skip trivial matches
                memories.append(Memory(
                    content=content,
                    agent=agent,
                    kind=kind,
                    source_session=session_id,
                    tags=[kind, agent],
                ))

    # Pattern: DID/NEXT/NEED checkpoints
    did_blocks = re.findall(r"(?:DID|DONE|SHIPPED)[:\s]+(.+?)(?=\n(?:NEXT|NEED|$))", text, re.IGNORECASE | re.DOTALL)
    for block in did_blocks:
        for line in block.strip().split("\n"):
            line = line.strip().lstrip("- •")
            if len(line) > 30:
                memories.append(Memory(
                    content=line,
                    agent=agent,
                    kind="fact",
                    source_session=session_id,
                    tags=["checkpoint", agent],
                    confidence=0.7,
                ))

    # Pattern: Error/failure learnings
    for pattern in [
        r"(?:error|failure|bug|regression)[:\s]+(.+?)(?:\n|$)",
        r"(?:root cause|caused by)[:\s]+(.+?)(?:\n|$)",
    ]:
        for m in re.finditer(pattern, text, re.IGNORECASE):
            content = m.group(1).strip()
            if len(content) > 20:
                memories.append(Memory(
                    content=content,
                    agent=agent,
                    kind="learning",
                    source_session=session_id,
                    tags=["error", "learning", agent],
                    confidence=0.9,  # failures are high-confidence learnings
                ))

    return memories


def _try_link_and_publish(mem: Memory, store_result: dict):
    """Post-store: link to related memories + publish to mesh."""
    memory_id = str(store_result.get("id", ""))
    if not memory_id:
        return
    try:
        from memory_linker import link_new_memory, LinkStore
        store = LinkStore()
        links = link_new_memory(memory_id, mem.content, mem.agent, mem.kind, mem.tags, store)
    except Exception:
        links = []
    try:
        from memory_mesh import publish_memory_written, publish_memory_linked
        publish_memory_written(mem.agent, memory_id, mem.content, mem.kind, mem.tags)
        for link in links:
            publish_memory_linked(mem.agent, memory_id, link.target_id, link.relationship)
    except Exception:
        pass


def store_memory(mem: Memory) -> dict[str, Any]:
    """Store a memory in memU via HTTP API."""
    key = _resolve_key()
    if not key:
        return {"ok": False, "error": "no_api_key"}

    payload = json.dumps({
        "content": f"[{mem.kind}] [{mem.agent}] {mem.content}",
        "agent": mem.agent,
        "key": mem.kind,
        "namespace": "learnings",
        "metadata": {
            "kind": mem.kind,
            "confidence": mem.confidence,
            "tags": mem.tags,
            "source_session": mem.source_session,
            "timestamp": mem.timestamp,
            **(mem.meta or {}),
        },
    }).encode()

    req = urllib.request.Request(
        f"{MEMU_BASE}/api/v1/memu/add",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "X-MemU-Key": key,
            "X-API-Key": key,  # compatibility
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read())
    except (urllib.error.URLError, urllib.error.HTTPError) as e:
        return {"ok": False, "error": str(e)}


def search_similar(query: str, limit: int = 5) -> list[dict]:
    """Search memU for similar memories (dedup check)."""
    key = _resolve_key()
    if not key:
        return []

    url = f"{MEMU_BASE}/api/v1/memu/search-text?q={urllib.request.quote(query)}&limit={limit}"
    req = urllib.request.Request(url, headers={"X-MemU-Key": key, "X-API-Key": key})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())
            return data.get("results", [])
    except Exception:
        return []


def deduplicate(memories: list[Memory]) -> list[Memory]:
    """Remove memories that are too similar to existing ones in memU."""
    unique = []
    for mem in memories:
        existing = search_similar(mem.content, limit=3)
        # Simple dedup: if top result content is very similar, skip
        is_dup = False
        for ex in existing:
            ex_content = ex.get("content", "")
            # Quick similarity: shared word ratio
            words_new = set(mem.content.lower().split())
            words_ex = set(ex_content.lower().split())
            if words_new and words_ex:
                overlap = len(words_new & words_ex) / max(len(words_new), len(words_ex))
                if overlap > 0.8:
                    is_dup = True
                    break
        if not is_dup:
            unique.append(mem)
    return unique


def process_session(text: str, agent: str, session_id: str = "", dedup: bool = True) -> ExtractionResult:
    """Full pipeline: extract (LLM preferred, pattern fallback) → dedup → store → return results."""
    # Try LLM extraction first (Agno-style)
    memories = extract_via_llm_if_available(text, agent, session_id)
    # Fall back to pattern-based extraction
    if memories is None:
        memories = extract_learnings_from_text(text, agent, session_id)
    raw_count = len(memories)

    if dedup and memories:
        memories = deduplicate(memories)

    # Create episode for this session
    episode_id = session_id or f"{agent}-{int(time.time())}"
    try:
        from temporal_memory import EpisodeStore
        ep_store = EpisodeStore()
        ep_store.create_episode(episode_id, agent)
    except Exception:
        ep_store = None

    stored = 0
    for mem in memories:
        result = store_memory(mem)
        if result.get("ok"):
            stored += 1
            _try_link_and_publish(mem, result)
            # Track in episode
            memory_id = str(result.get("id", ""))
            if ep_store and memory_id:
                try:
                    ep_store.add_memory_to_episode(episode_id, memory_id)
                except Exception:
                    pass

    return ExtractionResult(memories=memories, raw_count=raw_count, stored_count=stored)


# === HTTP Service (cross-gateway access) ===

def _handle_request(environ: dict) -> tuple[int, dict]:
    """Simple WSGI-compatible request handler."""
    path = environ.get("PATH_INFO", "/")
    method = environ.get("REQUEST_METHOD", "GET")

    if path == "/health":
        return 200, {"ok": True, "service": "memory-learning-engine"}

    if path == "/extract" and method == "POST":
        body = environ["wsgi.input"].read(int(environ.get("CONTENT_LENGTH", 0)))
        data = json.loads(body)
        result = process_session(
            text=data["text"],
            agent=data.get("agent", "unknown"),
            session_id=data.get("session_id", ""),
            dedup=data.get("dedup", True),
        )
        return 200, {
            "ok": True,
            "raw_count": result.raw_count,
            "stored_count": result.stored_count,
            "memories": [asdict(m) for m in result.memories],
        }

    if path == "/links" and method == "GET":
        from urllib.parse import parse_qs
        qs = parse_qs(environ.get("QUERY_STRING", ""))
        memory_id = qs.get("id", [""])[0]
        try:
            from memory_linker import LinkStore
            store = LinkStore()
            if memory_id:
                links = store.get_links(memory_id)
            else:
                links = []
            stats = store.get_stats()
            return 200, {"ok": True, "links": links, "stats": stats}
        except Exception as e:
            return 200, {"ok": False, "error": str(e)}

    if path == "/evolve" and method == "POST":
        try:
            from memory_linker import run_evolution
            from memory_mesh import publish_evolution_complete
            result = run_evolution()
            publish_evolution_complete(result)
            return 200, {"ok": True, **result}
        except Exception as e:
            return 200, {"ok": False, "error": str(e)}

    if path == "/mesh/events" and method == "GET":
        from urllib.parse import parse_qs
        qs = parse_qs(environ.get("QUERY_STRING", ""))
        since = float(qs.get("since", ["0"])[0])
        limit = int(qs.get("limit", ["50"])[0])
        try:
            from memory_mesh import read_fallback_events
            events = read_fallback_events(since, limit)
            return 200, {"ok": True, "events": events, "count": len(events)}
        except Exception as e:
            return 200, {"ok": False, "error": str(e)}

    if path == "/episodes" and method == "GET":
        from urllib.parse import parse_qs
        qs = parse_qs(environ.get("QUERY_STRING", ""))
        agent = qs.get("agent", [None])[0]
        try:
            from temporal_memory import EpisodeStore
            store = EpisodeStore()
            if qs.get("today"):
                episodes = store.get_today_episodes(agent)
            else:
                since = float(qs.get("since", ["0"])[0])
                episodes = store.get_episodes(agent=agent, since_ts=since)
            stats = store.get_stats()
            return 200, {"ok": True, "episodes": episodes, "stats": stats}
        except Exception as e:
            return 200, {"ok": False, "error": str(e)}

    if path == "/temporal-search" and method == "GET":
        from urllib.parse import parse_qs
        qs = parse_qs(environ.get("QUERY_STRING", ""))
        query = qs.get("q", [""])[0]
        agent = qs.get("agent", [None])[0]
        since_hours = float(qs.get("hours", ["0"])[0]) or None
        limit = int(qs.get("limit", ["10"])[0])
        try:
            from temporal_memory import temporal_search
            results = temporal_search(query, agent=agent, since_hours=since_hours, limit=limit)
            return 200, {"ok": True, "results": results, "count": len(results)}
        except Exception as e:
            return 200, {"ok": False, "error": str(e)}

    if path == "/search" and method == "GET":
        from urllib.parse import parse_qs
        qs = parse_qs(environ.get("QUERY_STRING", ""))
        query = qs.get("q", [""])[0]
        limit = int(qs.get("limit", ["5"])[0])
        results = search_similar(query, limit)
        return 200, {"ok": True, "results": results}

    return 404, {"error": "not_found"}


def run_server(port: int = 8765):
    """Run as a simple HTTP server for cross-gateway access."""
    from http.server import HTTPServer, BaseHTTPRequestHandler
    import io

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            environ = {"PATH_INFO": self.path.split("?")[0], "REQUEST_METHOD": "GET",
                       "QUERY_STRING": self.path.split("?", 1)[1] if "?" in self.path else ""}
            status, body = _handle_request(environ)
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def do_POST(self):
            length = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(length)
            environ = {"PATH_INFO": self.path, "REQUEST_METHOD": "POST",
                       "CONTENT_LENGTH": str(length), "wsgi.input": io.BytesIO(raw)}
            status, body = _handle_request(environ)
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def log_message(self, format, *args):
            pass  # suppress logs

    server = HTTPServer(("0.0.0.0", port), Handler)
    print(f"Memory Learning Engine running on http://0.0.0.0:{port}")
    server.serve_forever()


# === CLI ===

if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "serve":
        port = int(sys.argv[2]) if len(sys.argv) > 2 else 8765
        run_server(port)
    elif len(sys.argv) > 1 and sys.argv[1] == "extract":
        # Read from stdin or file
        text = sys.stdin.read() if (len(sys.argv) < 3 or sys.argv[2] == "-") else open(sys.argv[2]).read()
        agent = sys.argv[3] if len(sys.argv) > 3 else "unknown"
        result = process_session(text, agent)
        print(json.dumps({
            "raw_count": result.raw_count,
            "stored_count": result.stored_count,
            "memories": [asdict(m) for m in result.memories],
        }, indent=2))
    else:
        print("Usage:")
        print("  python learning_engine.py serve [port]    — Run HTTP service")
        print("  python learning_engine.py extract [file] [agent]  — Extract from text")
        print("  echo 'text' | python learning_engine.py extract - agent")
