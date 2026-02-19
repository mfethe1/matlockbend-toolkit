#!/usr/bin/env python3
import json
import re
import sys
import html
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

PERCENT_RE = re.compile(r"\b(\d{1,3})\s*%")
DTE_RE = re.compile(r"\b(\d+\s*DTE|0DTE|1DTE|2DTE)\b", re.IGNORECASE)
RISK_RE = re.compile(r"\b(stop loss|risk reward|risk-reward|max loss|take profit|position size)\b", re.IGNORECASE)
ENTRY_RE = re.compile(r"\b(entry|breakout|pullback|support|resistance|VWAP|EMA|MACD|RSI)\b", re.IGNORECASE)


def video_id(url: str) -> str | None:
    u = urllib.parse.urlparse(url)
    q = urllib.parse.parse_qs(u.query)
    if "youtube.com" in u.netloc and u.path == "/watch":
        return q.get("v", [None])[0]
    if "youtu.be" in u.netloc:
        return u.path.strip("/") or None
    if "youtube.com" in u.netloc and u.path.startswith("/shorts/"):
        return u.path.split("/shorts/")[-1].split("/")[0]
    return None


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read()


def get_title(vid: str) -> str:
    try:
        oembed = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={vid}&format=json"
        data = json.loads(fetch(oembed).decode("utf-8", errors="ignore"))
        return data.get("title", "(unknown)")
    except Exception:
        return "(unknown)"


def get_transcript(vid: str) -> str:
    langs = ["en", "en-US", "en-GB"]
    for lang in langs:
        try:
            url = f"https://www.youtube.com/api/timedtext?v={vid}&lang={lang}"
            raw = fetch(url)
            if b"<text" not in raw:
                continue
            root = ET.fromstring(raw.decode("utf-8", errors="ignore"))
            parts = []
            for n in root.findall("text"):
                parts.append(html.unescape("".join(n.itertext())).replace("\n", " ").strip())
            txt = " ".join([p for p in parts if p])
            if txt.strip():
                return txt
        except Exception:
            continue
    return ""


def analyze(text: str) -> dict:
    p = [int(x) for x in PERCENT_RE.findall(text)]
    claims = [x for x in p if 50 <= x <= 100]
    return {
        "length": len(text),
        "win_rate_claims": sorted(set(claims)),
        "mentions_dte": sorted(set([m.upper() for m in DTE_RE.findall(text)])),
        "has_entry_signals": bool(ENTRY_RE.search(text)),
        "has_risk_rules": bool(RISK_RE.search(text)),
        "red_flags": [
            f"high win-rate claim {c}% needs expectancy proof" for c in sorted(set(claims)) if c >= 80
        ],
    }


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("Usage: extract_youtube_trading.py <url> [url...]")
        return 1

    out = []
    for url in argv[1:]:
        vid = video_id(url)
        if not vid:
            out.append({"url": url, "error": "could not parse video id"})
            continue

        title = get_title(vid)
        transcript = get_transcript(vid)
        rec = {
            "url": url,
            "video_id": vid,
            "title": title,
            "transcript_found": bool(transcript),
            "analysis": analyze(transcript) if transcript else {"note": "no caption transcript available"},
            "transcript_preview": transcript[:600] if transcript else "",
        }
        out.append(rec)

    print(json.dumps({"videos": out}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))