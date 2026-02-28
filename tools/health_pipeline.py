#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
from pathlib import Path
from statistics import mean
from typing import Any

BASE = Path("artifacts/health_pipeline")
TIMELINE = BASE / "health-timeline.jsonl"
CONFIG = BASE / "config.json"
REPORTS = BASE / "reports"


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def ensure() -> None:
    BASE.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    if not CONFIG.exists():
        CONFIG.write_text(
            json.dumps(
                {
                    "oura_json": "artifacts/health_pipeline/incoming/oura.json",
                    "apple_csv": "artifacts/health_pipeline/incoming/apple_health.csv",
                    "withings_json": "artifacts/health_pipeline/incoming/withings.json",
                    "lookback_days": 35,
                    "health_channel": "",
                },
                indent=2,
            ),
            encoding="utf-8",
        )


def append_entries(entries: list[dict[str, Any]]) -> int:
    ensure()
    with TIMELINE.open("a", encoding="utf-8") as f:
        for e in entries:
            f.write(json.dumps(e) + "\n")
    return len(entries)


def normalize_oura(path: str) -> list[dict[str, Any]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    out = []
    for d in data.get("daily", []):
        ts = d.get("timestamp") or d.get("day")
        for k, unit in [
            ("sleep_total_minutes", "min"),
            ("sleep_deep_minutes", "min"),
            ("sleep_rem_minutes", "min"),
            ("hrv", "ms"),
            ("readiness", "score"),
            ("activity_score", "score"),
        ]:
            if k in d:
                out.append({"timestamp": ts, "source": "oura", "metric": k, "value": float(d[k]), "unit": unit})
    return out


def normalize_apple_csv(path: str) -> list[dict[str, Any]]:
    out = []
    with Path(path).open("r", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            ts = r.get("timestamp") or r.get("date") or r.get("startDate")
            metric = (r.get("metric") or r.get("type") or "").strip().lower()
            val = r.get("value", "")
            unit = r.get("unit", "")
            if not ts or not metric or val == "":
                continue
            try:
                v = float(val)
            except Exception:
                continue
            out.append({"timestamp": ts, "source": "apple_health", "metric": metric, "value": v, "unit": unit})
    return out


def normalize_withings(path: str) -> list[dict[str, Any]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    out = []
    for m in data.get("measurements", []):
        ts = m.get("timestamp") or m.get("date")
        for k, unit in [
            ("weight", "kg"),
            ("body_fat_percent", "%"),
            ("muscle_mass", "kg"),
            ("water_percent", "%"),
        ]:
            if k in m:
                out.append({"timestamp": ts, "source": "withings", "metric": k, "value": float(m[k]), "unit": unit})
    return out


def read_timeline(days: int) -> list[dict[str, Any]]:
    if not TIMELINE.exists():
        return []
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)
    out = []
    for ln in TIMELINE.read_text(encoding="utf-8", errors="ignore").splitlines():
        try:
            o = json.loads(ln)
        except Exception:
            continue
        ts = o.get("timestamp")
        try:
            d = dt.datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        except Exception:
            continue
        if d >= cutoff:
            out.append(o)
    return out


def _series(entries: list[dict[str, Any]], metric: str) -> list[float]:
    return [float(e["value"]) for e in entries if e.get("metric") == metric]


def trend_analysis(entries: list[dict[str, Any]]) -> dict[str, Any]:
    sleep = _series(entries, "sleep_total_minutes")
    hrv = _series(entries, "hrv")
    weight = _series(entries, "weight")
    activity = _series(entries, "activity_score") + _series(entries, "steps")

    flags = []
    if len(sleep) >= 3 and all(x < 390 for x in sleep[-3:]):
        flags.append("poor_sleep_streak")
    if len(hrv) >= 4 and mean(hrv[-2:]) < mean(hrv[: max(1, len(hrv)//2)]) * 0.9:
        flags.append("hrv_drop")
    if len(weight) >= 7 and abs(weight[-1] - weight[0]) >= 1.0:
        flags.append("weight_change_1kg_plus")

    cross = {}
    if sleep and activity:
        cross["sleep_vs_activity_note"] = "Sleep and activity tracked; inspect low-sleep + low-activity clusters."
    if weight:
        cross["weight_vs_nutrition_note"] = "Weight trend observed; correlate with nutrition logs if available."

    return {
        "flags": flags,
        "averages": {
            "sleep_total_minutes": round(mean(sleep), 1) if sleep else None,
            "hrv": round(mean(hrv), 1) if hrv else None,
            "weight": round(mean(weight), 2) if weight else None,
        },
        "cross_reference": cross,
    }


def llm_like_summary(entries: list[dict[str, Any]], trend: dict[str, Any]) -> dict[str, Any]:
    avg = trend.get("averages", {})
    flags = trend.get("flags", [])
    summary = ["Daily health summary:"]
    if avg.get("sleep_total_minutes") is not None:
        summary.append(f"- Average sleep: {avg['sleep_total_minutes']} min")
    if avg.get("hrv") is not None:
        summary.append(f"- Average HRV: {avg['hrv']} ms")
    if avg.get("weight") is not None:
        summary.append(f"- Average weight: {avg['weight']} kg")
    summary.append(f"- Trend flags: {', '.join(flags) if flags else 'none'}")

    tips = []
    if "poor_sleep_streak" in flags:
        tips.append("Prioritize earlier wind-down and consistent sleep timing for 3 nights.")
    if "hrv_drop" in flags:
        tips.append("Reduce intensity 24-48h and increase recovery inputs (sleep/hydration).")
    if "weight_change_1kg_plus" in flags:
        tips.append("Review recent nutrition/sodium shifts and weekly weight averages.")
    if not tips:
        tips.append("Maintain current routine; keep consistency and monitor trends.")

    return {
        "summary_text": "\n".join(summary),
        "coaching_tips": tips,
    }


def morning_run() -> dict[str, Any]:
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    total = 0
    imported = {}

    for key, fn, normalizer in [
        ("oura_json", "oura", normalize_oura),
        ("apple_csv", "apple_health", normalize_apple_csv),
        ("withings_json", "withings", normalize_withings),
    ]:
        p = Path(cfg.get(key, ""))
        if p.exists():
            rows = normalizer(str(p))
            n = append_entries(rows)
            imported[fn] = n
            total += n
        else:
            imported[fn] = 0

    lookback = int(cfg.get("lookback_days", 35))
    recent = read_timeline(lookback)
    trend = trend_analysis(recent)
    summary = llm_like_summary(recent, trend)

    ts = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    out = {
        "run_at": now_iso(),
        "imported": imported,
        "total_imported": total,
        "lookback_days": lookback,
        "trend": trend,
        "daily_summary": summary["summary_text"],
        "coaching_tips": summary["coaching_tips"],
        "health_channel": cfg.get("health_channel", ""),
    }
    (REPORTS / f"morning_{ts}.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    (REPORTS / f"morning_{ts}.md").write_text(
        out["daily_summary"] + "\n\nCoaching tips:\n- " + "\n- ".join(out["coaching_tips"]) + "\n",
        encoding="utf-8",
    )
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Health data pipeline")
    sub = ap.add_subparsers(dest="cmd", required=True)

    o = sub.add_parser("connector-oura")
    o.add_argument("--input", required=True)

    a = sub.add_parser("connector-apple")
    a.add_argument("--input", required=True)

    w = sub.add_parser("connector-withings")
    w.add_argument("--input", required=True)

    sub.add_parser("morning-run")

    tr = sub.add_parser("trend")
    tr.add_argument("--days", type=int, default=35)

    args = ap.parse_args()
    ensure()
    
    # Simple circuit check
    cb = Path("/Users/mfethe/openclaw-shared/workspace/tools/api_circuit_breaker.py")
    if cb.exists():
        import subprocess
        try:
            ret = subprocess.call(["python3", str(cb), "--check"])
            if ret != 0:
                print(json.dumps({"ok": False, "error": "API Circuit Open (Rate Limited)"}))
                return 75
        except Exception as e:
            print(f"Error checking circuit: {e}")
            pass

    if args.cmd == "connector-oura":
        rows = normalize_oura(args.input)
        out = {"ok": True, "source": "oura", "normalized": len(rows), "appended": append_entries(rows)}
    elif args.cmd == "connector-apple":
        rows = normalize_apple_csv(args.input)
        out = {"ok": True, "source": "apple_health", "normalized": len(rows), "appended": append_entries(rows)}
    elif args.cmd == "connector-withings":
        rows = normalize_withings(args.input)
        out = {"ok": True, "source": "withings", "normalized": len(rows), "appended": append_entries(rows)}
    elif args.cmd == "morning-run":
        out = morning_run()
    elif args.cmd == "trend":
        entries = read_timeline(args.days)
        out = {"ok": True, "entries": len(entries), "analysis": trend_analysis(entries)}
    else:
        out = {"ok": False}

    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
