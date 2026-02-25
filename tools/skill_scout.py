#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
from datetime import datetime, timezone
from typing import Any
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = pathlib.Path("/Users/mfethe/openclaw-shared/workspace")
CFG_PATH = ROOT / "tools" / "skill_scout_queries.json"
OUT_DIR = ROOT / "memu-dashboard" / "reports" / "skill-scout"


class HttpResult:
    def __init__(self, ok: bool, status_code: int, text: str):
        self.ok = ok
        self.status_code = status_code
        self.text = text

    def json(self) -> dict[str, Any]:
        payload = json.loads(self.text)
        if isinstance(payload, dict):
            return payload
        return {}


def now_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")


def safe_get(
    url: str, *, headers: dict[str, str] | None = None, timeout: int = 20
) -> HttpResult | None:
    try:
        req = Request(url, headers=headers or {})
        with urlopen(req, timeout=timeout) as response:
            text = response.read().decode("utf-8", errors="replace")
            status = int(getattr(response, "status", 200))
            return HttpResult(ok=200 <= status < 300, status_code=status, text=text)
    except Exception:
        return None


def github_search(topic: str, per_topic: int, min_stars: int) -> list[dict[str, Any]]:
    token = os.getenv("GITHUB_TOKEN", "").strip()
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    query = quote(f"{topic} language:python stars:>={min_stars}")
    url = f"https://api.github.com/search/repositories?q={query}&sort=updated&order=desc&per_page={per_topic}"
    r = safe_get(url, headers=headers, timeout=25)
    if r is None or not r.ok:
        return []
    data = r.json()
    out: list[dict[str, Any]] = []
    for item in data.get("items", [])[:per_topic]:
        out.append(
            {
                "source": "github",
                "topic": topic,
                "name": item.get("full_name"),
                "url": item.get("html_url"),
                "description": (item.get("description") or "")[:300],
                "stars": int(item.get("stargazers_count") or 0),
                "updated_at": item.get("updated_at"),
                "license": ((item.get("license") or {}).get("spdx_id") or "unknown"),
                "archived": bool(item.get("archived")),
                "fork": bool(item.get("fork")),
            }
        )
    return out


def arxiv_search(topic: str, per_topic: int) -> list[dict[str, Any]]:
    q = quote(f"all:{topic}")
    url = f"https://export.arxiv.org/api/query?search_query={q}&start=0&max_results={per_topic}&sortBy=submittedDate&sortOrder=descending"
    r = safe_get(url, timeout=25)
    if r is None or not r.ok:
        return []
    xml = r.text
    entries = re.findall(r"<entry>(.*?)</entry>", xml, re.S)
    out: list[dict[str, Any]] = []
    for block in entries[:per_topic]:
        title = _xml_text(block, "title")
        link = _xml_link(block)
        published = _xml_text(block, "published")
        summary = (_xml_text(block, "summary") or "").replace("\n", " ").strip()
        out.append(
            {
                "source": "arxiv",
                "topic": topic,
                "title": title,
                "url": link,
                "published": published,
                "summary": summary[:320],
            }
        )
    return out


def clawhub_search(topic: str, per_topic: int) -> list[dict[str, Any]]:
    brave_key = os.getenv("BRAVE_API_KEY", "").strip()
    if not brave_key:
        return []
    q = quote(f"site:clawhub.com {topic} skill")
    url = f"https://api.search.brave.com/res/v1/web/search?q={q}&count={per_topic}&search_lang=en&country=US"
    headers = {"X-Subscription-Token": brave_key, "Accept": "application/json"}
    r = safe_get(url, headers=headers, timeout=25)
    if r is None or not r.ok:
        return []
    data = r.json()
    items = (((data or {}).get("web") or {}).get("results") or [])[:per_topic]
    out: list[dict[str, Any]] = []
    for item in items:
        out.append(
            {
                "source": "clawhub",
                "topic": topic,
                "title": item.get("title"),
                "url": item.get("url"),
                "description": (item.get("description") or "")[:280],
            }
        )
    return out


def score_candidate(item: dict[str, Any]) -> dict[str, Any]:
    risk_flags: list[str] = []
    trust = 0
    impact = 0

    text = f"{item.get('name', '')} {item.get('title', '')} {item.get('description', '')} {item.get('summary', '')}".lower()
    if any(
        k in text
        for k in [
            "exploit",
            "bypass",
            "malware",
            "credential stealer",
            "prompt injection payload",
        ]
    ):
        risk_flags.append("high_risk_keywords")

    if item.get("source") == "github":
        stars = int(item.get("stars") or 0)
        impact += min(5, stars // 200)
        if item.get("license") in {"MIT", "Apache-2.0", "BSD-3-Clause", "BSD-2-Clause"}:
            trust += 2
        elif item.get("license") == "unknown":
            risk_flags.append("unknown_license")
        if item.get("archived"):
            risk_flags.append("archived_repo")
        if item.get("fork"):
            risk_flags.append("fork_repo")
        trust += 1
    elif item.get("source") == "arxiv":
        trust += 2
        impact += 2
    elif item.get("source") == "clawhub":
        trust += 1
        impact += 2

    action = "reject"
    if not risk_flags and trust >= 2 and impact >= 2:
        action = "quarantine"
    if not risk_flags and trust >= 3 and impact >= 3:
        action = "evaluate"

    return {
        **item,
        "score": {"trust": trust, "impact": impact, "risk_count": len(risk_flags)},
        "risk_flags": risk_flags,
        "recommended_action": action,
    }


def _xml_text(block: str, tag: str) -> str:
    m = re.search(rf"<{tag}>(.*?)</{tag}>", block, re.S)
    if not m:
        return ""
    return re.sub(r"\s+", " ", m.group(1)).strip()


def _xml_link(block: str) -> str:
    m = re.search(r'<link[^>]+href="([^"]+)"', block)
    return m.group(1) if m else ""


def write_report(
    report: dict[str, Any], stamp: str
) -> tuple[pathlib.Path, pathlib.Path]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    json_path = OUT_DIR / f"{stamp}.json"
    md_path = OUT_DIR / f"{stamp}.md"
    json_path.write_text(json.dumps(report, indent=2))

    lines: list[str] = []
    lines.append(f"# Skill Scout {stamp}")
    lines.append("")
    lines.append("## Summary")
    lines.append(f"- candidates: {len(report['candidates'])}")
    lines.append(f"- evaluate: {report['counts']['evaluate']}")
    lines.append(f"- quarantine: {report['counts']['quarantine']}")
    lines.append(f"- reject: {report['counts']['reject']}")
    lines.append("")
    lines.append("## Top Evaluate Candidates")

    evaluate = [
        c for c in report["candidates"] if c["recommended_action"] == "evaluate"
    ]
    evaluate = sorted(
        evaluate,
        key=lambda c: (c["score"]["trust"], c["score"]["impact"]),
        reverse=True,
    )
    for c in evaluate[:15]:
        label = c.get("name") or c.get("title") or "unknown"
        lines.append(f"- {label} [{c['source']}] ({c.get('url', '')})")
        lines.append(
            f"  - trust={c['score']['trust']} impact={c['score']['impact']} risks={','.join(c['risk_flags']) if c['risk_flags'] else 'none'}"
        )

    lines.append("")
    lines.append("## Mandatory Safety Gates Before Install")
    lines.append("- provenance check (source owner, repo/activity history, license)")
    lines.append("- isolated validation run (sandboxed shell, no production creds)")
    lines.append("- static review of tool calls and outbound network behavior")
    lines.append("- rollback plan and kill-switch verified")
    md_path.write_text("\n".join(lines) + "\n")
    return json_path, md_path


def run(config: dict[str, Any]) -> dict[str, Any]:
    topics = list(config.get("topics") or [])
    gcfg = config.get("github") or {}
    acfg = config.get("arxiv") or {}
    ccfg = config.get("clawhub") or {}

    raw: list[dict[str, Any]] = []
    for topic in topics:
        raw.extend(
            github_search(
                topic, int(gcfg.get("per_topic", 8)), int(gcfg.get("min_stars", 30))
            )
        )
        raw.extend(arxiv_search(topic, int(acfg.get("per_topic", 5))))
        raw.extend(clawhub_search(topic, int(ccfg.get("per_topic", 5))))

    scored = [score_candidate(x) for x in raw]
    counts = {"evaluate": 0, "quarantine": 0, "reject": 0}
    for item in scored:
        counts[item["recommended_action"]] += 1

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "topics": topics,
        "counts": counts,
        "candidates": scored,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default=str(CFG_PATH))
    args = parser.parse_args()

    config = json.loads(pathlib.Path(args.config).read_text())
    stamp = now_stamp()
    report = run(config)
    json_path, md_path = write_report(report, stamp)
    print(str(md_path))
    print(str(json_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
