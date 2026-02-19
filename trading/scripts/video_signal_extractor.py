#!/usr/bin/env python3
import subprocess, sys, re, datetime, pathlib

URLS = sys.argv[1:]
if not URLS:
    print("Usage: video_signal_extractor.py <youtube_url> ...")
    sys.exit(1)

out_dir = pathlib.Path("/Users/mfethe/openclaw-shared/workspace/trading/research")
out_dir.mkdir(parents=True, exist_ok=True)

def run(cmd):
    p = subprocess.run(cmd, shell=True, text=True, capture_output=True)
    return p.stdout.strip() if p.returncode == 0 else p.stderr.strip()

def extract(url):
    cmd = f"summarize \"{url}\" --youtube auto --extract-only --max-output-tokens 1200"
    return run(cmd)

def score(text):
    t = text.lower()
    features = {
        "expected_move": int("expected move" in t),
        "orb": int("opening range" in t or "orb" in t),
        "tp_25": int("25%" in t and "profit" in t),
        "early_entry": int("first half hour" in t or "first 30" in t or "early" in t),
        "defined_risk": int("credit spread" in t or "iron condor" in t or "defined risk" in t),
        "risk_rules": int("stop" in t or "risk" in t),
    }
    total = sum(features.values())
    return total, features

rows = []
for u in URLS:
    tr = extract(u)
    s, feats = score(tr)
    rows.append((u, tr, s, feats))

now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
report = [f"# Video Strategy Extraction Report\n", f"Generated: {now}\n"]
for i,(u,tr,s,feats) in enumerate(rows,1):
    snippet = tr[:900].replace("\n"," ")
    report.append(f"## Video {i}\n- URL: {u}\n- Signal Quality Score: {s}/6\n- Features: {feats}\n- Transcript Snippet:\n> {snippet}\n")

# Synthesis
report.append("## Synthesis: What to Implement\n")
report.append("1. Early entry window (first 30 min) only for 0DTE premium sales.\n")
report.append("2. Expected-move anchored short strikes + defined-risk wings.\n")
report.append("3. 25% max-profit take-profit automation for 0DTE structures.\n")
report.append("4. No re-entry after TP on same day; avoid overtrading.\n")
report.append("5. ORB + flow confluence gate before trigger.\n")

path = out_dir / f"video_strategy_synthesis_{datetime.date.today()}.md"
path.write_text("\n".join(report))
print(path)
