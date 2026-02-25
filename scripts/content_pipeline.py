#!/usr/bin/env python3
"""Content idea pipeline and deduplication engine.

Features:
- Trigger-based idea intake from a message containing keywords (default: "content idea")
- Search KB for related content via semantic query
- Discover discourse from social platforms (YouTube/X/Instagram) with graceful fallback
- Deduplicate ideas by vector similarity against idea store (hard gate)
- Create content card in PM tool (JiraFlow-compatible, generic HTTP API)
- Output completion payload suitable for posting back in the original thread
- Management CLI for idea lifecycle + query + catalog rollups
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

try:
    from sentence_transformers import SentenceTransformer
except Exception:  # pragma: no cover - optional install path
    SentenceTransformer = None  # type: ignore

# Local KB re-use (best effort if path is present)
SCRIPT_DIR = Path(__file__).resolve().parent
RAG_DB_PATH = SCRIPT_DIR / "kb.sqlite"
try:
    from rag_kb import KBConfig, query_kb  # type: ignore
except Exception:  # pragma: no cover
    KBConfig = None  # type: ignore
    query_kb = None  # type: ignore


DEFAULT_TRIGGER = "content idea"
DEFAULT_IDEA_DUP_THRESHOLD = 0.40
DEFAULT_IDEA_DB = Path(os.getenv("IDEA_DB_PATH", SCRIPT_DIR / "content_ideas.sqlite"))
DEFAULT_CATALOG_DB = Path(os.getenv("CONTENT_CATALOG_DB_PATH", SCRIPT_DIR / "content_catalog.sqlite"))
DEFAULT_MODEL = os.getenv("KB_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")


class PipelineError(RuntimeError):
    pass


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def safe_json(v: Any) -> str:
    return json.dumps(v, ensure_ascii=False)


def ensure_db(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as c:
        c.execute("PRAGMA foreign_keys = ON;")
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS ideas (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              topic TEXT NOT NULL,
              idea_text TEXT NOT NULL,
              summary TEXT NOT NULL,
              outline TEXT,
              source_urls TEXT,
              kb_matches TEXT,
              social_matches TEXT,
              embedding TEXT NOT NULL,
              status TEXT NOT NULL CHECK(status IN ('proposed','accepted','rejected','produced','duplicate')),
              metadata TEXT NOT NULL,
              created_at TEXT NOT NULL,
              updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS idea_events (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              idea_id INTEGER NOT NULL,
              event_type TEXT NOT NULL,
              event_payload TEXT NOT NULL,
              created_at TEXT NOT NULL,
              FOREIGN KEY(idea_id) REFERENCES ideas(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_ideas_status ON ideas(status);
            CREATE INDEX IF NOT EXISTS idx_ideas_created_at ON ideas(created_at);
            """
        )


def ensure_catalog_db(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as c:
        c.execute("PRAGMA foreign_keys = ON;")
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS catalog_items (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              content_type TEXT NOT NULL,
              source_id TEXT,
              source_url TEXT,
              title TEXT,
              platform TEXT,
              metric_name TEXT,
              metric_value REAL,
              captured_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_catalog_items_captured_at ON catalog_items(captured_at);
            """
        )


def vector_to_list(v: Any) -> List[float]:
    if v is None:
        return []
    if isinstance(v, str):
        try:
            return [float(x) for x in json.loads(v)]
        except Exception:
            return []
    return [float(x) for x in list(v)]


def vector_norm(v: List[float]) -> float:
    return sum(x * x for x in v) ** 0.5


def cosine_similarity(a: List[float], b: List[float]) -> float:
    if not a or not b:
        return 0.0
    n = min(len(a), len(b))
    if n == 0:
        return 0.0
    a2 = a[:n]
    b2 = b[:n]
    num = sum(x * y for x, y in zip(a2, b2))
    den = vector_norm(a2) * vector_norm(b2)
    if den == 0:
        return 0.0
    return num / den


def get_model(name: str = DEFAULT_MODEL):
    if SentenceTransformer is None:
        raise PipelineError("sentence-transformers is required for embeddings")
    return SentenceTransformer(name)


def embed_texts(model, texts: List[str]) -> List[List[float]]:
    vecs = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    out: List[List[float]] = []
    for v in vecs:
        if hasattr(v, "tolist"):
            out.append([float(x) for x in v.tolist()])
        else:
            out.append([float(x) for x in v])
    return out


def _trigger_detected(message: str, trigger: str) -> bool:
    return trigger.lower() in (message or "").lower()


def clean_query(query: str) -> str:
    query = query.strip()
    # strip common prefixes: `content idea: ...` etc.
    m = re.search(r"content\s+idea\s*[:\-–—]?\s*(.*)", query, flags=re.IGNORECASE)
    if m and m.group(1).strip():
        return m.group(1).strip()
    return query


def fetch_knowledge_hits(
    query_text: str,
    k: int = 5,
    threshold: float = 0.2,
    kb_db: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    if query_kb is None or KBConfig is None:
        return []
    if not kb_db:
        # default KB path in repo/scripts
        kb_db = RAG_DB_PATH.expanduser()
    if not kb_db.exists():
        return []

    try:
        base_dir = kb_db.parent
        cfg = KBConfig(base_dir=base_dir, db_path=kb_db, lock_path=base_dir / "ingest.lock", model_name=os.getenv("KB_EMBEDDING_MODEL", DEFAULT_MODEL))
        return query_kb(cfg=cfg, query=query_text, limit=k, threshold=threshold)
    except Exception:
        return []


def _social_search_stub(platform: str, query_text: str, limit: int = 3) -> Dict[str, Any]:
    """Fails softly with explicit metadata-only results when credentials absent."""
    return {
        "platform": platform,
        "query": query_text,
        "results": [],
        "error": "credentials_or_api_not_available",
        "limit": limit,
    }


def _youtube_search(query_text: str, limit: int = 3) -> Dict[str, Any]:
    api_key = os.getenv("YOUTUBE_API_KEY")
    if not api_key:
        return _social_search_stub("youtube", query_text, limit)

    try:
        s_url = "https://www.googleapis.com/youtube/v3/search"
        s_params = {
            "part": "snippet",
            "q": query_text,
            "type": "video",
            "maxResults": max(1, min(10, limit)),
            "key": api_key,
        }
        s_resp = requests.get(s_url, params=s_params, timeout=20)
        s_resp.raise_for_status()
        s_data = s_resp.json()
        ids = [x.get("id", {}).get("videoId") for x in s_data.get("items", []) if x.get("id", {}).get("videoId")]
        if not ids:
            return {"platform": "youtube", "query": query_text, "results": [], "count": 0}

        v_url = "https://www.googleapis.com/youtube/v3/videos"
        v_resp = requests.get(
            v_url,
            params={"part": "snippet,statistics", "id": ",".join(ids), "key": api_key},
            timeout=20,
        )
        v_resp.raise_for_status()
        v_data = v_resp.json()

        results = []
        for item in v_data.get("items", []):
            stats = item.get("statistics", {})
            snippet = item.get("snippet", {})
            results.append(
                {
                    "platform": "youtube",
                    "id": item.get("id"),
                    "url": f"https://youtu.be/{item.get('id')}",
                    "title": snippet.get("title", ""),
                    "published_at": snippet.get("publishedAt", ""),
                    "views": int(stats.get("viewCount", 0) or 0),
                    "likes": int(stats.get("likeCount", 0) or 0),
                    "watch_time": None,
                    "subscribers": None,
                    "channel": snippet.get("channelTitle", ""),
                }
            )

        return {"platform": "youtube", "query": query_text, "results": results[:limit], "count": len(results)}
    except Exception as exc:
        return {"platform": "youtube", "query": query_text, "results": [], "error": str(exc)}


def _x_search(query_text: str, limit: int = 3) -> Dict[str, Any]:
    token = os.getenv("TWITTER_BEARER_TOKEN")
    if not token:
        return _social_search_stub("x", query_text, limit)

    try:
        # v2 search
        headers = {
            "Authorization": f"Bearer {token}",
        }
        resp = requests.get(
            "https://api.twitter.com/2/tweets/search/recent",
            headers=headers,
            params={
                "query": query_text,
                "max_results": max(10, min(100, limit * 4)),
                "tweet.fields": "created_at,public_metrics,author_id",
            },
            timeout=20,
        )
        if resp.status_code != 200:
            return {"platform": "x", "query": query_text, "results": [], "error": f"twitter_api_{resp.status_code}"}
        data = resp.json()
        tweets = data.get("data", [])
        results = []
        for t in tweets[:limit]:
            metrics = t.get("public_metrics", {}) or {}
            results.append(
                {
                    "platform": "x",
                    "id": t.get("id"),
                    "url": f"https://x.com/i/web/status/{t.get('id')}",
                    "text": t.get("text", ""),
                    "created_at": t.get("created_at", ""),
                    "likes": int(metrics.get("like_count", 0) or 0),
                    "retweets": int(metrics.get("retweet_count", 0) or 0),
                    "replies": int(metrics.get("reply_count", 0) or 0),
                    "impressions": int(metrics.get("impression_count", 0) or 0),
                }
            )
        return {"platform": "x", "query": query_text, "results": results, "count": len(results)}
    except Exception as exc:
        return {"platform": "x", "query": query_text, "results": [], "error": str(exc)}


def _instagram_search(query_text: str, limit: int = 3) -> Dict[str, Any]:
    # Instagram API surface varies by app; keep as optional/stub-friendly.
    token = os.getenv("INSTAGRAM_ACCESS_TOKEN")
    account = os.getenv("INSTAGRAM_ACCOUNT_ID")
    if not token or not account:
        return _social_search_stub("instagram", query_text, limit)

    try:
        # Placeholder approach: retrieve recent media and filter by caption keyword (best effort)
        media_url = f"https://graph.facebook.com/v22.0/{account}/media"
        # We ask for media fields only, then run keyword filter locally on captions.
        resp = requests.get(
            media_url,
            params={"fields": "caption,id,media_url,permalink,timestamp", "access_token": token, "limit": max(10, limit * 4)},
            timeout=20,
        )
        if resp.status_code != 200:
            return {"platform": "instagram", "query": query_text, "results": [], "error": f"instagram_api_{resp.status_code}"}
        items = resp.json().get("data", [])
        q = (query_text or "").lower()
        filtered = [x for x in items if q in str(x.get("caption", "")).lower()]
        results = []
        for row in filtered[:limit]:
            results.append(
                {
                    "platform": "instagram",
                    "id": row.get("id"),
                    "url": row.get("permalink"),
                    "caption": row.get("caption", ""),
                    "published_at": row.get("timestamp"),
                    "likes": None,
                    "impressions": None,
                    "engagement": None,
                }
            )
        return {"platform": "instagram", "query": query_text, "results": results, "count": len(results)}
    except Exception as exc:
        return {"platform": "instagram", "query": query_text, "results": [], "error": str(exc)}


def gather_social_discourse(query_text: str, include_youtube: bool = True, include_x: bool = True, include_instagram: bool = True, limit: int = 3) -> List[Dict[str, Any]]:
    out = []
    if include_youtube:
        out.append(_youtube_search(query_text, limit=limit))
    if include_x:
        out.append(_x_search(query_text, limit=limit))
    if include_instagram:
        out.append(_instagram_search(query_text, limit=limit))
    return out


def _build_outline(topic: str) -> str:
    return "\n".join(
        [
            f"Idea topic: {topic}",
            "1) Problem statement / hook",
            "2) 3 key points with examples",
            "3) Source-backed evidence section",
            "4) CTA + distribution angle",
            "5) Next-action checklist",
        ]
    )


def _format_sources_from_hits(kb_hits: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    sources = []
    for h in kb_hits:
        sources.append(
            {
                "url": h.get("source_url"),
                "title": h.get("title"),
                "score": h.get("score"),
                "snippet": (h.get("content", "")[:260] + "...") if h.get("content") else "",
                "source_type": h.get("source_type"),
                "fetched_at": h.get("fetched_at"),
            }
        )
    return sources


def _normalize_status(s: str) -> str:
    s = (s or "").strip().lower()
    if s in {"proposed", "accepted", "rejected", "produced", "duplicate"}:
        return s
    return "proposed"


def check_duplicate(idea_text: str, idea_db: Path, model_name: str = DEFAULT_MODEL, threshold: float = DEFAULT_IDEA_DUP_THRESHOLD) -> Optional[Dict[str, Any]]:
    ensure_db(idea_db)
    model = get_model(model_name)
    emb = embed_texts(model, [idea_text])[0]
    with sqlite3.connect(idea_db) as c:
        rows = c.execute(
            "SELECT id, idea_text, embedding, status, created_at FROM ideas ORDER BY id DESC"
        ).fetchall()

    best = {"similarity": 0.0, "match": None}
    for rid, text, emb_blob, status, created_at in rows:
        prior = vector_to_list(emb_blob)
        sim = cosine_similarity(emb, prior)
        if sim > best["similarity"]:
            best = {"similarity": sim, "match": {"id": rid, "idea_text": text, "status": status, "created_at": created_at}}

    if best["similarity"] >= threshold:
        return {
            "blocked": True,
            "similarity": best["similarity"],
            "candidate": best["match"],
            "threshold": threshold,
        }
    return None


def create_pm_card(payload: Dict[str, Any], pm_base: Optional[str] = None, pm_token: Optional[str] = None, pm_path: str = "/api/v1/content/cards") -> Dict[str, Any]:
    """Generic PM creation call (JiraFlow-compatible)."""
    pm_base = pm_base or os.getenv("JIRAFLOW_API_BASE", "https://api-production-86f5.up.railway.app")
    token = pm_token or os.getenv("JIRAFLOW_API_KEY")
    if not token:
        return {"ok": False, "reason": "missing_jiraflow_api_key"}

    url = (os.getenv("JIRAFLOW_PM_CREATE_URL") or (pm_base.rstrip("/") + pm_path)).strip()
    headers = {
        "X-API-Key": token,
        "Content-Type": "application/json",
    }
    try:
        r = requests.post(url, headers=headers, json=payload, timeout=30)
        if 200 <= r.status_code < 300:
            return {"ok": True, "status_code": r.status_code, "response": r.json() if r.text else {}}
        return {"ok": False, "status_code": r.status_code, "response": safe_json(r.text[:1000])}
    except Exception as exc:
        return {"ok": False, "reason": str(exc)}


def reply_to_thread(text: str, thread: Optional[str], webhook: Optional[str] = None, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    if not webhook:
        webhook = os.getenv("CONTENT_PIPELINE_REPLY_WEBHOOK")

    data = {
        "thread": thread,
        "message": text,
        "payload": payload or {},
        "sent_at": now_iso(),
    }
    if webhook:
        try:
            req = requests.post(webhook, json=data, timeout=20)
            return {"ok": 200 <= req.status_code < 300, "status_code": req.status_code, "response": req.text[:250]}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    return {"ok": True, "status": "printed", "payload": data}


def upsert_event(conn: sqlite3.Connection, idea_id: int, event_type: str, payload: Dict[str, Any]) -> None:
    conn.execute(
        "INSERT INTO idea_events (idea_id, event_type, event_payload, created_at) VALUES (?, ?, ?, ?)",
        (idea_id, event_type, safe_json(payload), now_iso()),
    )


def propose_from_message(
    message: str,
    thread: Optional[str],
    idea_db: Path = DEFAULT_IDEA_DB,
    model_name: str = DEFAULT_MODEL,
    duplicate_threshold: float = DEFAULT_IDEA_DUP_THRESHOLD,
    trigger: str = DEFAULT_TRIGGER,
    send_reply: bool = False,
    reply_webhook: Optional[str] = None,
    pm_base: Optional[str] = None,
    pm_token: Optional[str] = None,
) -> Dict[str, Any]:
    if not _trigger_detected(message, trigger):
        return {"status": "ignored", "reason": f"trigger_not_found:{trigger}"}

    ensure_db(idea_db)
    topic = clean_query(message)
    if not topic:
        return {"status": "ignored", "reason": "empty_topic"}

    kb_hits = fetch_knowledge_hits(topic, k=5, threshold=0.20)
    social_hits = gather_social_discourse(topic, limit=3)

    duplicate = check_duplicate(topic, idea_db, model_name=model_name, threshold=duplicate_threshold)

    model = get_model(model_name)
    emb = embed_texts(model, [topic])[0]

    outline = _build_outline(topic)

    if duplicate:
        duplicate_id = duplicate["candidate"]["id"] if duplicate.get("candidate") else None
        summary = {
            "topic": topic,
            "status": "duplicate",
            "duplicate_of": duplicate,
            "kb_matches": _format_sources_from_hits(kb_hits),
            "social_discourse": social_hits,
            "outline": outline,
        }

        with sqlite3.connect(idea_db) as c:
            cur = c.execute(
                "INSERT INTO ideas(topic, idea_text, summary, outline, source_urls, kb_matches, social_matches, embedding, status, metadata, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    topic,
                    topic,
                    f"Duplicate candidate (similarity {duplicate['similarity']:.3f})",
                    outline,
                    safe_json([]),
                    safe_json(_format_sources_from_hits(kb_hits)),
                    safe_json(social_hits),
                    safe_json(emb),
                    "duplicate",
                    safe_json({"thread": thread, "model": model_name, "duplicate_threshold": duplicate_threshold, "duplicate_of": duplicate_id}),
                    now_iso(),
                    now_iso(),
                ),
            )
            idea_id = int(cur.lastrowid)
            upsert_event(c, idea_id, "dedupe_block", duplicate)
            c.commit()
        summary["id"] = idea_id

        if thread:
            text = f"⚠️ Duplicate idea blocked. Topic: {topic}. Similarity: {duplicate['similarity']:.0%} to idea #{duplicate_id}."
            delivery = reply_to_thread(text, thread, webhook=reply_webhook, payload=summary)
            summary["reply"] = delivery
        return summary

    source_urls = [r.get("url") for r in _format_sources_from_hits(kb_hits) if r.get("url")]
    pm_payload = {
        "title": f"Content idea: {topic[:90]}",
        "summary": "\n".join([f"KB source: {x['url']}" for x in _format_sources_from_hits(kb_hits)]) or "No direct KB hits in first scan.",
        "outline": outline,
        "source_urls": source_urls,
        "tags": ["content-idea", "auto-generated", trigger.replace(" ", "-")],
        "status": "proposed",
        "metadata": {
            "kb_matches": _format_sources_from_hits(kb_hits),
            "social_discourse": social_hits,
            "thread": thread,
        },
    }
    pm_result = create_pm_card(pm_payload, pm_base=pm_base, pm_token=pm_token)

    with sqlite3.connect(idea_db) as c:
        cur = c.execute(
            "INSERT INTO ideas(topic, idea_text, summary, outline, source_urls, kb_matches, social_matches, embedding, status, metadata, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                topic,
                topic,
                "Auto-generated content idea from trigger",
                outline,
                safe_json(source_urls),
                safe_json(_format_sources_from_hits(kb_hits)),
                safe_json(social_hits),
                safe_json(emb),
                "proposed",
                safe_json({"thread": thread, "pm": pm_result}),
                now_iso(),
                now_iso(),
            ),
        )
        idea_id = int(cur.lastrowid)
        upsert_event(c, idea_id, "proposed", {
            "message": message,
            "kb_matches": _format_sources_from_hits(kb_hits),
            "social_hits": social_hits,
            "pm": pm_result,
            "thread": thread,
        })
        c.commit()

    result = {
        "status": "proposed",
        "id": idea_id,
        "topic": topic,
        "kb_matches": _format_sources_from_hits(kb_hits),
        "social_discourse": social_hits,
        "pm": pm_result,
    }

    if thread:
        text = (
            f"✅ Idea proposed: {topic}\n"
            f"KB matches: {len(result['kb_matches'])}, social sources: {len(social_hits)}\n"
            f"PM card: {'created' if pm_result.get('ok') else 'not created'}"
        )
        result["reply"] = reply_to_thread(text, thread, webhook=reply_webhook, payload=result)
        if send_reply:
            # if requested, always return webhook call result in top-level
            pass

    return result


def list_ideas(idea_db: Path = DEFAULT_IDEA_DB, status: Optional[str] = None, limit: int = 50, days: Optional[int] = None) -> List[Dict[str, Any]]:
    ensure_db(idea_db)
    clauses = []
    args: List[Any] = []
    if status:
        clauses.append("status = ?")
        args.append(_normalize_status(status))
    if days:
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        clauses.append("created_at >= ?")
        args.append(cutoff)

    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    with sqlite3.connect(idea_db) as c:
        rows = c.execute(
            f"SELECT id, topic, status, created_at, updated_at, summary FROM ideas{where} ORDER BY id DESC LIMIT ?",
            (*args, limit),
        ).fetchall()

    return [
        {
            "id": r[0],
            "topic": r[1],
            "status": r[2],
            "created_at": r[3],
            "updated_at": r[4],
            "summary": r[5],
        }
        for r in rows
    ]


def update_idea_status(idea_id: int, status: str, idea_db: Path = DEFAULT_IDEA_DB, reason: str = "") -> Dict[str, Any]:
    ensure_db(idea_db)
    status = _normalize_status(status)
    ts = now_iso()
    with sqlite3.connect(idea_db) as c:
        cur = c.execute("UPDATE ideas SET status = ?, updated_at = ? WHERE id = ?", (status, ts, idea_id))
        c.commit()
        ok = int(cur.rowcount) > 0
        if ok:
            upsert_event(c, idea_id, "status_update", {"status": status, "reason": reason, "at": ts})
            c.commit()
    return {"ok": ok, "id": idea_id, "status": status}


def delete_old_rows(path: Path, days: int = 365) -> Dict[str, Any]:
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    ensure_db(path)
    with sqlite3.connect(path) as c:
        cur = c.execute("DELETE FROM ideas WHERE created_at < ?", (cutoff,))
        c.commit()
    return {"deleted": int(cur.rowcount), "cutoff": cutoff}


def refresh_catalog(catalog_db: Path = DEFAULT_CATALOG_DB, days: int = 90) -> Dict[str, Any]:
    """Aggregate recent platform metrics into one catalog table."""
    ensure_catalog_db(catalog_db)
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    yt_db = Path(os.getenv("YOUTUBE_ANALYTICS_DB_PATH", SCRIPT_DIR / "youtube_analytics.sqlite")).expanduser()
    x_db = Path(os.getenv("X_ANALYTICS_DB_PATH", SCRIPT_DIR / "x_analytics.sqlite")).expanduser()
    ig_db = Path(os.getenv("INSTAGRAM_ANALYTICS_DB_PATH", SCRIPT_DIR / "instagram_analytics.sqlite")).expanduser()

    inserted = 0
    with sqlite3.connect(catalog_db) as c:
        c.execute("DELETE FROM catalog_items WHERE captured_at >= ?", (cutoff.isoformat(),))

        for platform, db_path in [("youtube", yt_db), ("x", x_db), ("instagram", ig_db)]:
            if not db_path.exists():
                continue

            with sqlite3.connect(db_path) as p:
                try:
                    cols = {row[1] for row in p.execute("PRAGMA table_info(snapshots)").fetchall()}
                    id_field = "source_id"
                    if "channel_id" in cols:
                        id_field = "COALESCE(source_id, channel_id)"
                    elif "account_handle" in cols:
                        id_field = "COALESCE(source_id, account_handle)"
                    elif "account_id" in cols:
                        id_field = "COALESCE(source_id, account_id)"

                    rows = p.execute(
                        f"SELECT collected_at, metric_name, metric_value, source_url, title, {id_field} as source_identifier FROM snapshots WHERE collected_at >= ? ORDER BY collected_at DESC",
                        (cutoff.isoformat(),),
                    ).fetchall()
                except Exception:
                    continue

            for ts, metric_name, metric_value, source_url, title, source_identifier in rows:
                c.execute(
                    "INSERT INTO catalog_items (content_type, source_id, source_url, title, platform, metric_name, metric_value, captured_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        "content",
                        source_identifier,
                        source_url,
                        title or "",
                        platform,
                        metric_name,
                        float(metric_value or 0.0),
                        ts,
                    ),
                )
                inserted += 1
        c.commit()

    return {"inserted": inserted, "cutoff_days": days, "catalog_db": str(catalog_db)}


def query_catalog(catalog_db: Path = DEFAULT_CATALOG_DB, days: int = 90, platform: Optional[str] = None, limit: int = 200) -> List[Dict[str, Any]]:
    ensure_catalog_db(catalog_db)
    since = datetime.now(timezone.utc) - timedelta(days=days)
    with sqlite3.connect(catalog_db) as c:
        sql = "SELECT content_type, source_id, source_url, title, platform, metric_name, metric_value, captured_at FROM catalog_items WHERE captured_at >= ?"
        args: List[Any] = [since.isoformat()]
        if platform:
            sql += " AND platform = ?"
            args.append(platform)
        sql += " ORDER BY captured_at DESC LIMIT ?"
        args.append(limit)
        rows = c.execute(sql, args).fetchall()

    return [
        {
            "content_type": r[0],
            "source_id": r[1],
            "source_url": r[2],
            "title": r[3],
            "platform": r[4],
            "metric_name": r[5],
            "metric_value": r[6],
            "captured_at": r[7],
        }
        for r in rows
    ]


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Content idea pipeline CLI")
    p.add_argument("--idea-db", default=str(DEFAULT_IDEA_DB), help="Path to idea dedupe DB")
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--duplicate-threshold", default=str(DEFAULT_IDEA_DUP_THRESHOLD), type=float)

    sub = p.add_subparsers(dest="cmd", required=True)

    trigger = sub.add_parser("trigger", help="Process inbound message and propose idea if keyword matched")
    trigger.add_argument("message", nargs="?", default="")
    trigger.add_argument("--thread", default=None)
    trigger.add_argument("--trigger", default=DEFAULT_TRIGGER)
    trigger.add_argument("--send-reply", action="store_true")
    trigger.add_argument("--reply-webhook", default=None)
    trigger.add_argument("--pm-base", default=None)
    trigger.add_argument("--pm-token", default=None)

    li = sub.add_parser("list", help="List ideas")
    li.add_argument("--status", default=None)
    li.add_argument("--days", default=None, type=int)
    li.add_argument("--limit", default=50, type=int)

    up = sub.add_parser("set-status", help="Set idea status")
    up.add_argument("idea_id", type=int)
    up.add_argument("status", choices=["proposed", "accepted", "rejected", "produced", "duplicate"])
    up.add_argument("--reason", default="")

    dup = sub.add_parser("dedupe", help="Check duplicate score only")
    dup.add_argument("idea_text")

    cat = sub.add_parser("refresh-catalog", help="Refresh rolling content catalog")
    cat.add_argument("--days", default=90, type=int)
    cat.add_argument("--catalog-db", default=str(DEFAULT_CATALOG_DB))

    qcat = sub.add_parser("catalog", help="Query content catalog")
    qcat.add_argument("--days", default=90, type=int)
    qcat.add_argument("--platform", default=None)
    qcat.add_argument("--limit", default=200, type=int)
    qcat.add_argument("--catalog-db", default=str(DEFAULT_CATALOG_DB))

    purge = sub.add_parser("purge", help="Purge old ideas")
    purge.add_argument("--days", default=365, type=int)

    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    idea_db = Path(args.idea_db)

    try:
        if args.cmd == "trigger":
            out = propose_from_message(
                message=args.message,
                thread=args.thread,
                idea_db=idea_db,
                model_name=args.model,
                duplicate_threshold=args.duplicate_threshold,
                trigger=args.trigger,
                send_reply=args.send_reply,
                reply_webhook=args.reply_webhook,
                pm_base=args.pm_base,
                pm_token=args.pm_token,
            )
            print(safe_json(out))
            return 0

        if args.cmd == "list":
            print(safe_json(list_ideas(idea_db, status=args.status, limit=args.limit, days=args.days)))
            return 0

        if args.cmd == "set-status":
            print(safe_json(update_idea_status(args.idea_id, args.status, idea_db=idea_db, reason=args.reason)))
            return 0

        if args.cmd == "dedupe":
            d = check_duplicate(args.idea_text, idea_db, model_name=args.model, threshold=args.duplicate_threshold)
            print(safe_json(d or {"blocked": False, "similarity": 0.0, "threshold": args.duplicate_threshold}))
            return 0

        if args.cmd == "purge":
            print(safe_json(delete_old_rows(idea_db, days=args.days)))
            return 0

        if args.cmd == "refresh-catalog":
            print(safe_json(refresh_catalog(Path(args.catalog_db), days=args.days)))
            return 0

        if args.cmd == "catalog":
            print(safe_json(query_catalog(Path(args.catalog_db), days=args.days, platform=args.platform, limit=args.limit)))
            return 0
    except PipelineError as exc:
        print(safe_json({"error": str(exc)}))
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
