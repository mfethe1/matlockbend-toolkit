#!/usr/bin/env python3
"""
Reply tracker: scans protelynx INBOX for replies from outreach recipients.
Updates conversion_metrics.json with reply_rate.
"""
import subprocess, json, re, glob, os
from datetime import datetime, timezone

OUTREACH_DIR = os.path.dirname(os.path.abspath(__file__))
METRICS_PATH = os.path.join(OUTREACH_DIR, "conversion_metrics.json")

def get_sent_emails():
    """Collect all recipient emails from send logs."""
    recipients = set()
    for log in glob.glob(os.path.join(OUTREACH_DIR, "send_log_*.txt")):
        with open(log) as f:
            for line in f:
                m = re.search(r'recipient=([^\s/]+)', line)
                if m and 'status=SENT' in line:
                    recipients.add(m.group(1).lower())
    return recipients

def get_inbox_senders():
    """Pull last 200 inbox envelopes from protelynx via himalaya."""
    result = subprocess.run(
        ["himalaya", "envelope", "list", "-a", "protelynx", "-f", "INBOX",
         "-o", "json", "-s", "500"],
        capture_output=True, text=True, timeout=30
    )
    if result.returncode != 0 or not result.stdout.strip():
        return set()
    try:
        envelopes = json.loads(result.stdout)
        senders = set()
        for env in envelopes:
            sender = env.get("from", {})
            if isinstance(sender, list):
                for s in sender:
                    addr = s.get("addr", "").lower()
                    if addr:
                        senders.add(addr)
            elif isinstance(sender, dict):
                addr = sender.get("addr", "").lower()
                if addr:
                    senders.add(addr)
        return senders
    except Exception:
        return set()

def main():
    sent = get_sent_emails()
    inbox = get_inbox_senders()
    
    # Find overlap by DOMAIN (catches replies from different addresses at same company)
    sent_domains = {addr.split("@")[1] for addr in sent if "@" in addr}
    inbox_domains = {addr.split("@")[1] for addr in inbox if "@" in addr
                     and "mailer-daemon" not in addr and "postmaster" not in addr}
    replied_domains = sent_domains & inbox_domains
    replied = replied_domains  # use domains for reply tracking
    reply_count = len(replied)
    total_sent = len(sent)
    reply_rate = reply_count / total_sent if total_sent > 0 else 0.0
    
    print(f"sent={total_sent} inbox_scanned={len(inbox)} replied={reply_count} reply_rate={reply_rate:.2%}")
    if replied:
        print("Replies from:", ", ".join(sorted(replied)))
    
    # Update conversion_metrics.json
    if os.path.exists(METRICS_PATH):
        with open(METRICS_PATH) as f:
            metrics = json.load(f)
        metrics["reply_rate"] = reply_rate
        metrics["reply_count"] = reply_count
        metrics["reply_emails"] = sorted(replied)
        metrics["reply_checked_at"] = datetime.now(timezone.utc).isoformat()
        with open(METRICS_PATH, "w") as f:
            json.dump(metrics, f, indent=2)
        print(f"Updated {METRICS_PATH}")

if __name__ == "__main__":
    main()
