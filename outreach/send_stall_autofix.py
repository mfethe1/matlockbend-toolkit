#!/usr/bin/env python3
"""
send_stall_autofix.py — Detects critical outreach send stall and alerts via Telegram.
Runs as part of Rosie hourly self-improvement loop.
"""
import json, os, subprocess, sys
from pathlib import Path

SCORECARD = Path(__file__).parent / "ops_scorecard.json"
STATE_FILE = Path(__file__).parent.parent / "self_improvement/state/send_stall_alert_state.json"
STATE_FILE.parent.mkdir(parents=True, exist_ok=True)

def load_scorecard():
    if not SCORECARD.exists():
        return None
    with open(SCORECARD) as f:
        return json.load(f)

def load_state():
    if STATE_FILE.exists():
        with open(STATE_FILE) as f:
            return json.load(f)
    return {"last_alerted_drought_days": 0, "last_alert_band": ""}

def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)

def main():
    sc = load_scorecard()
    if not sc:
        print("NO_SCORECARD")
        return

    band = sc.get("band", "")
    drought = sc.get("inputs", {}).get("send_drought_days", 0)
    stall_tier = sc.get("inputs", {}).get("send_stall_risk_tier", "")

    state = load_state()
    prev_drought = state.get("last_alerted_drought_days", 0)

    # Alert if RED band AND drought increased by >=1 day since last alert
    if band == "RED" and stall_tier == "critical" and drought >= prev_drought + 1:
        msg = (
            f"🔴 OUTREACH STALL ALERT (Rosie)\n"
            f"Send drought: {drought:.1f} days | Band: {band} | Tier: {stall_tier}\n"
            f"Action required: resume JiraFlow email sending NOW.\n"
            f"Run: python3 outreach/run_followups.py (or equivalent send script)"
        )
        print(f"ALERT: {msg}")
        state["last_alerted_drought_days"] = drought
        state["last_alert_band"] = band
        save_state(state)
        sys.exit(2)  # exit code 2 = alert fired
    else:
        print(f"OK drought={drought:.1f} band={band} prev_alerted={prev_drought:.1f} — no new alert needed")
        sys.exit(0)

if __name__ == "__main__":
    main()
