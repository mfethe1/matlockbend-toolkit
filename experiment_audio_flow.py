#!/usr/bin/env python3
"""
Toolchain Pressure-Test: Audio Ticker Cross-Referencing
Experiment: SENTIMENT (YouTube/AudioPod) -> FLOW (UnusualWhales) Scoring.

Logic:
1. Load latest tickers from AudioPod analysis.
2. For each ticker, fetch recent UnusualWhales flow alerts.
3. Score candidates based on cross-signal alignment (e.g., Audio mentioned + Institutional Flow present).
4. Output to toolstack-lab for review.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime
from pathlib import Path

# Prefer canonical SMB mount, then fallback to mounted aliases if available.
EDRIVE_PROJECT_ROOT = next(
    (
        Path(c) / "Projects" / "agent-coordination"
        for c in (
            "/Volumes/EDrive-1",  # Canonical SMB mount
            "/Volumes/EDrive",
            str(Path.home() / "EDrive-mount"),
        )
        if Path(c).exists()
    ),
    Path.home() / "EDrive-mount" / "Projects" / "agent-coordination",
)
PROJECT_ROOT = EDRIVE_PROJECT_ROOT
METRICS_DIR = PROJECT_ROOT / "research" / "metrics"
LAB_DIR = PROJECT_ROOT / "toolstack-lab" / datetime.now().strftime("%Y-%m-%d")

# Add scripts to path for importing unusualwhales_client
sys.path.append(str(PROJECT_ROOT / "scripts"))

try:
    import unusualwhales_client as uw
except ImportError:
    print("ERROR: Could not import unusualwhales_client.py")
    sys.exit(1)

def load_audio_tickers():
    path = METRICS_DIR / "audio_tickers_latest.json"
    if not path.exists():
        print(f"No audio tickers found at {path}")
        return []
    try:
        data = json.loads(path.read_text())
        tickers = data.get("tickers", [])
        # Also check notes for manual entries if needed
        return [t.upper() for t in tickers if isinstance(t, str)]
    except Exception as e:
        print(f"Error loading audio tickers: {e}")
        return []

def main():
    LAB_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%H%M")
    output_md = LAB_DIR / f"{timestamp}_audio_flow_alignment.md"
    output_json = LAB_DIR / f"{timestamp}_audio_flow_alignment.json"

    print(f"Starting Alignment Experiment: {timestamp}")

    # 1. Load Audio Tickers
    # Note: If latest is failed (as seen in logs), we use a hardcoded fallback list for the experiment
    # to test the scoring logic.
    audio_tickers = load_audio_tickers()
    notes = "Loaded from metrics/audio_tickers_latest.json"
    if not audio_tickers:
        audio_tickers = ["NVDA", "AAPL", "TSLA", "MSFT", "AMD"] # Standard watchlist fallback
        notes = "Fallback list used (latest audio analysis reported failure)"

    print(f"Tickers to test: {audio_tickers}")

    results = {
        "ts": datetime.now().isoformat(),
        "notes": notes,
        "candidates": []
    }

    # 2. Fetch and Score
    for ticker in audio_tickers:
        print(f"Fetching flow for {ticker}...")
        alerts = uw.get_flow_alerts(limit=50, ticker=ticker)
        unusual = uw.filter_unusual_activity(alerts, min_premium=50000, min_volume_oi=1.5)

        score = 0
        sentiment = "NEUTRAL"
        if unusual:
            # Basic alignment score: Institutional flow present for an audio-mentioned ticker
            score += 50 
            # Bonus for high premium total
            total_premium = sum(u['premium'] for u in unusual)
            if total_premium > 500000: score += 20
            if total_premium > 1000000: score += 30

            # Bonus for sweeps
            if any(u.get('has_sweep') for u in unusual):
                score += 15

            # Sentiment derivation
            bid = sum(u.get('bid_side_prem', 0) for u in unusual)
            ask = sum(u.get('ask_side_prem', 0) for u in unusual)
            sentiment = uw.get_sentiment_from_flow(bid, ask)

        results["candidates"].append({
            "ticker": ticker,
            "score": score,
            "flow_sentiment": sentiment,
            "unusual_count": len(unusual),
            "total_premium": sum(u['premium'] for u in unusual) if unusual else 0,
            "flow_highlights": unusual[:3] if unusual else []
        })

    # 3. Sort and save
    results["candidates"].sort(key=lambda x: x["score"], reverse=True)

    with open(output_json, "w") as f:
        json.dump(results, f, indent=2)

    # Generate Markdown Report
    report = [
        f"# Toolstack Alignment: Audio Sentiment vs Flow ({timestamp})",
        f"**Source:** {notes}",
        "",
        "## Summary",
        "| Ticker | Score | Sentiment | Unusual Trades | Total Premium |",
        "| :--- | :--- | :--- | :--- | :--- |"
    ]

    for c in results["candidates"]:
        report.append(f"| {c['ticker']} | {c['score']} | {c['flow_sentiment']} | {c['unusual_count']} | ${c['total_premium']:,.2f} |")

    report.append("\n## Analysis")
    top = results["candidates"][0]
    if top["score"] > 50:
        report.append(f"**High Confidence:** {top['ticker']} shows strong alignment between audio mention and institutional flow.")
    else:
        report.append("No high-confidence alignment found in this run.")

    output_md.write_text("\n".join(report))
    print(f"Experiment complete. Artifacts saved to {LAB_DIR}")

if __name__ == "__main__":
    main()
