#!/usr/bin/env python3
"""
run_followups.py — Execute overdue JiraFlow follow-up emails via himalaya (protelynx account).
Usage:
    python3 outreach/run_followups.py           # dry-run (no sends)
    python3 outreach/run_followups.py --send    # actually send

Follow-up template: brief 2-line check-in referencing initial JiraFlow intro.
Logs each send to send_log_YYYY-MM-DD.txt.
"""
import csv, os, subprocess, sys, datetime, pathlib, json

QUEUE_CSV = pathlib.Path(__file__).parent / "followup_execution_queue.csv"
SUPPRESSION_FILE = pathlib.Path(__file__).parent / "suppression_list.json"
LOG_DIR = pathlib.Path(__file__).parent

# Load suppression list
_suppressed = set()
if SUPPRESSION_FILE.exists():
    try:
        _suppressed = set(json.load(open(SUPPRESSION_FILE)).get("addresses", []))
    except Exception:
        pass
FROM_ACCOUNT = "protelynx"
FROM_EMAIL = "michael.fethe@protelynx.ai"
DRY_RUN = "--send" not in sys.argv
JSON_OUTPUT = "--json" in sys.argv
MAX_SEND = None
if "--max" in sys.argv:
    try:
        MAX_SEND = max(0, int(sys.argv[sys.argv.index("--max") + 1]))
    except Exception:
        print("invalid --max value")
        sys.exit(2)

FOLLOWUP_SUBJECT = "Re: JiraFlow for {company}"

# Per-company personalized snippets for higher reply rates
COMPANY_CONTEXT = {
    "MorelandConnect": "teams running complex connectivity projects",
    "Kingsmen Digital Ventures": "digital product teams",
    "ClearObject": "IoT and cloud engineering teams",
    "Appfire": "Atlassian ecosystem teams",
    "Avenga": "Atlassian Platinum partner teams implementing Jira at scale",
    "Contegix": "Jira Cloud and ITSM managed services teams",
    "RightStar": "enterprise agile transformation teams using Jira Align and SAFe",
    "Expium": "ITSM and Agile-at-Scale Atlassian delivery teams",
    "Modus Create": "digital transformation teams running Jira Cloud migrations",
    "ServiceRocket": "Atlassian enablement and training teams",
}

DEFAULT_CONTEXT = "engineering teams"

def build_body(company: str) -> str:
    ctx = COMPANY_CONTEXT.get(company, DEFAULT_CONTEXT)
    return f"""Hi,

Just circling back on JiraFlow — we built it specifically for {ctx} who need early visibility into blockers before they slip a sprint.

Would a quick 20-minute call make sense this week? Happy to walk through a live demo with your Jira data.

Best,
Michael
Protelynx.ai
"""

def send_followup(recipient: str, company: str, dry_run: bool) -> dict:
    subject = FOLLOWUP_SUBJECT.format(company=company)
    body = build_body(company)
    if dry_run:
        return {"status": "DRY_RUN", "recipient": recipient, "subject": subject}
    try:
        # Build RFC-822 raw message; pipe via stdin (passing as arg causes himalaya crash)
        raw_msg = (
            f"From: {FROM_EMAIL}\r\n"
            f"To: {recipient}\r\n"
            f"Subject: {subject}\r\n"
            f"Content-Type: text/plain; charset=utf-8\r\n"
            f"\r\n"
            f"{body}"
        )
        result = subprocess.run(
            ["himalaya", "message", "send", "-a", FROM_ACCOUNT],
            input=raw_msg, capture_output=True, text=True, timeout=30
        )
        if result.returncode == 0:
            return {"status": "SENT", "recipient": recipient}
        else:
            return {"status": "ERROR", "recipient": recipient, "error": result.stderr.strip()}
    except Exception as e:
        return {"status": "ERROR", "recipient": recipient, "error": str(e)}

def append_log(entry: dict):
    today = datetime.date.today().isoformat()
    log_path = LOG_DIR / f"send_log_{today}.txt"
    ts = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    line = (f"{ts} / channel=email / recipient={entry['recipient']} / "
            f"status={entry['status']} / company={entry.get('company','')} / "
            f"type=followup\n")
    with open(log_path, "a") as f:
        f.write(line)

def main():
    if not QUEUE_CSV.exists():
        print("no queue file found")
        sys.exit(1)

    with open(QUEUE_CSV) as f:
        rows = list(csv.DictReader(f))

    mode = "DRY-RUN" if DRY_RUN else "LIVE"
    selected = rows if MAX_SEND is None else rows[:MAX_SEND]
    print(f"mode={mode} queue={len(rows)} selected={len(selected)}")

    sent = 0
    errors = 0
    for row in selected:
        recipient = row["recipient"]
        company = row["company"]
        if recipient in _suppressed:
            print(f"  SUPPRESSED → {recipient} ({company})")
            continue
        result = send_followup(recipient, company, DRY_RUN)
        result["company"] = company
        status = result["status"]
        print(f"  {status} → {recipient} ({company})")
        if not DRY_RUN:
            append_log(result)
        if status == "SENT":
            sent += 1
        elif status == "ERROR":
            errors += 1
            print(f"    error: {result.get('error')}")

    summary = {
        "mode": mode,
        "queue": len(rows),
        "selected": len(selected),
        "sent": sent,
        "errors": errors,
        "dry_run": DRY_RUN,
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    print(f"done: sent={sent} errors={errors} dry_run={DRY_RUN}")
    if JSON_OUTPUT:
        print(json.dumps(summary))

if __name__ == "__main__":
    main()
