#!/usr/bin/env python3
"""BuildBid Continuous Monitor — checks all endpoints every 60s, Telegram alerts on 2+ consecutive failures."""

import time, json, urllib.request, urllib.parse, urllib.error, sys
from datetime import datetime, timezone

BOT_TOKEN = "8330733602:AAE4hlDQxJqqzCWvyuK0JdUKwc7HL8drITI"
CHAT_ID   = "-1003854403199"
THREAD_ID = "1"
INTERVAL  = 60
LOG_FILE  = "scripts/monitor.log"

CHECKS = [
    ("GET", "https://buildbid.app/",           200),
    ("GET", "https://buildbid.app/login",       200),
    ("GET", "https://buildbid.app/billing",      200),
    ("GET", "https://buildbid.app/auth/callback",200),
    ("GET", "https://buildbid.app/api/health",  200),
    ("GET", "https://buildbid.app/api/init",    200),
    ("GET", "https://buildbid.app/dashboard",   307),
    ("GET", "https://buildbid.app/upload",      307),
]

fail_count: dict[str, int] = {}
alerted: dict[str, bool] = {}

def ts():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def log(msg: str):
    line = f"[{ts()}] {msg}"
    print(line, flush=True)
    with open(LOG_FILE, "a") as f:
        f.write(line + "\n")

def tg(text: str):
    try:
        data = urllib.parse.urlencode({
            "chat_id": CHAT_ID,
            "message_thread_id": THREAD_ID,
            "text": text,
            "parse_mode": "HTML",
        }).encode()
        req = urllib.request.Request(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
            data=data, method="POST"
        )
        urllib.request.urlopen(req, timeout=10)
    except Exception as e:
        log(f"TG send failed: {e}")

def check(method: str, url: str, expected: int) -> tuple[int, str]:
    import subprocess
    try:
        result = subprocess.run(
            ["/usr/bin/curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
             "--max-redirs", "0", "--connect-timeout", "10",
             "-A", "BuildBid-Monitor/1.0",
             "-X", method, url],
            capture_output=True, text=True, timeout=15
        )
        code = int(result.stdout.strip()) if result.stdout.strip().isdigit() else 0
        return code, ""
    except Exception as e:
        return 0, str(e)

def run_cycle():
    all_pass = True
    for method, url, expected in CHECKS:
        code, err = check(method, url, expected)
        key = url

        if code == expected:
            if fail_count.get(key, 0) > 0 and alerted.get(key):
                tg(f"✅ <b>BuildBid RECOVERY</b>\n{url}\nBack to {code}")
                log(f"RECOVERY {url}")
            fail_count[key] = 0
            alerted[key] = False
            log(f"PASS  {code}  {url}")
        else:
            fail_count[key] = fail_count.get(key, 0) + 1
            cnt = fail_count[key]
            detail = err or f"got {code}, expected {expected}"
            log(f"FAIL  {code}  {url}  [{detail}]  consecutive={cnt}")
            all_pass = False

            if cnt >= 2 and not alerted.get(key):
                alerted[key] = True
                tg(f"🚨 <b>BuildBid ALERT</b>\n{url}\nExpected: {expected} | Got: {code}\nConsecutive failures: {cnt}")
                log(f"ALERTED telegram: {url}")

    # Extra: validate /api/health JSON
    import subprocess
    try:
        result = subprocess.run(
            ["/usr/bin/curl", "-s", "-A", "BuildBid-Monitor/1.0",
             "--connect-timeout", "10", "https://buildbid.app/api/health"],
            capture_output=True, text=True, timeout=15
        )
        body = json.loads(result.stdout)
        if body.get("status") == "ok":
            log("PASS  health_json OK")
        else:
            log(f"FAIL  health_json unexpected: {body}")
    except Exception as e:
        log(f"FAIL  health_json error: {e}")

    log(f"--- cycle done (all_pass={all_pass}) ---")

if __name__ == "__main__":
    log("=== BuildBid Monitor Started ===")
    tg("🟢 <b>BuildBid Monitor Online</b>\nChecking 8 endpoints every 60s")
    while True:
        try:
            run_cycle()
        except Exception as e:
            log(f"CYCLE ERROR: {e}")
        time.sleep(INTERVAL)
