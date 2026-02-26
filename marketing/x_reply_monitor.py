#!/usr/bin/env python3
"""
X/Twitter Reply + Mention Monitor
- Checks replies/mentions on our recent tweets
- Logs engagement data for the campaign optimizer
- Prints a summary for delivery to Telegram
"""

import os
import json
import urllib.request
import urllib.error
import urllib.parse
import hashlib
import hmac
import base64
import time as _time
from datetime import datetime, timezone
from pathlib import Path

BEARER_TOKEN    = "AAAAAAAAAAAAAAAAAAAAAJgz7gEAAAAAGhARDSQZDnC4lzlaGKSESttXpIQ%3Dy78WbanLgz98aIB3QLOcaV8kwPNCmuJEPKoG9tnhggL3RAXICd"
CONSUMER_KEY    = "JO4W83UvzVGpQgU1uCBL2MBhF"
CONSUMER_SECRET = "xGUOxKsGTFcdiKZ80wWZ4IMfQMdaVR9iRLo8V4xQY32lZjI9QB"
ACCESS_TOKEN    = "1931415117490495488-CJEtYPI7hl3GBUwL9vknGHsnEMIQmP"
ACCESS_SECRET   = "AjueRxSJFskXMlTTB9d7acm2yoHjOvZASy3PWjndZu52H"

STATE_FILE  = Path(__file__).parent / "x_post_state.json"
ENGAGE_FILE = Path(__file__).parent / "x_engagement_log.json"


def _oauth1_header(method, url, params=None):
    params = params or {}
    op = {
        "oauth_consumer_key": CONSUMER_KEY,
        "oauth_nonce": base64.b64encode(os.urandom(32)).decode().rstrip("="),
        "oauth_signature_method": "HMAC-SHA1",
        "oauth_timestamp": str(int(_time.time())),
        "oauth_token": ACCESS_TOKEN,
        "oauth_version": "1.0",
    }
    all_p = {**params, **op}
    sorted_p = "&".join(
        f"{urllib.parse.quote(k, safe='')}={urllib.parse.quote(v, safe='')}"
        for k, v in sorted(all_p.items())
    )
    base = "&".join([method.upper(), urllib.parse.quote(url, safe=""), urllib.parse.quote(sorted_p, safe="")])
    key = f"{urllib.parse.quote(CONSUMER_SECRET, safe='')}&{urllib.parse.quote(ACCESS_SECRET, safe='')}"
    sig = base64.b64encode(hmac.new(key.encode(), base.encode(), hashlib.sha1).digest()).decode()
    op["oauth_signature"] = sig
    return "OAuth " + ", ".join(
        f'{urllib.parse.quote(k, safe="")}="{urllib.parse.quote(v, safe="")}"'
        for k, v in sorted(op.items())
    )


def tw_get(url, params=None, use_oauth1=False):
    full_url = url
    if params:
        qs = "&".join(f"{k}={urllib.parse.quote(str(v))}" for k, v in params.items())
        full_url = f"{url}?{qs}"
    if use_oauth1:
        auth = _oauth1_header("GET", url, {k: str(v) for k, v in (params or {}).items()})
    else:
        auth = f"Bearer {BEARER_TOKEN}"
    req = urllib.request.Request(full_url, headers={"Authorization": auth})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read()), None
    except urllib.error.HTTPError as e:
        return None, f"HTTP {e.code}: {e.read().decode()[:200]}"
    except Exception as e:
        return None, str(e)


def get_own_user_id():
    data, err = tw_get("https://api.twitter.com/2/users/me",
                       {"user.fields": "id,name,username"}, use_oauth1=True)
    if err:
        return None, err
    return data["data"]["id"], None


def get_mentions(user_id, since_id=None):
    params = {
        "max_results": "20",
        "tweet.fields": "created_at,public_metrics,text",
        "expansions": "author_id",
        "user.fields": "username,name",
    }
    if since_id:
        params["since_id"] = since_id

    data, err = tw_get(
        f"https://api.twitter.com/2/users/{user_id}/mentions", params, use_oauth1=True
    )
    return data, err


def get_tweet_metrics(tweet_id):
    data, err = tw_get(
        f"https://api.twitter.com/2/tweets/{tweet_id}",
        {"tweet.fields": "public_metrics,created_at"}
    )
    return data, err


def load_engagement():
    if ENGAGE_FILE.exists():
        return json.loads(ENGAGE_FILE.read_text())
    return {"mentions": [], "tweet_metrics": {}, "last_mention_id": None}


def save_engagement(eng):
    ENGAGE_FILE.write_text(json.dumps(eng, indent=2))


def main():
    print(f"[reply-monitor] Running at {datetime.now().isoformat()}")
    eng = load_engagement()

    # 1. Get our user ID
    user_id, err = get_own_user_id()
    if err:
        print(f"[reply-monitor] Could not get user ID: {err}")
        # Try to continue with metrics only
    else:
        print(f"[reply-monitor] User ID: {user_id}")

        # 2. Check mentions
        mentions_data, err = get_mentions(user_id, eng.get("last_mention_id"))
        if err:
            print(f"[reply-monitor] Mentions error: {err}")
        elif mentions_data and mentions_data.get("data"):
            new_mentions = mentions_data["data"]
            print(f"[reply-monitor] {len(new_mentions)} new mention(s)")
            for m in new_mentions:
                entry = {
                    "id": m["id"],
                    "text": m["text"],
                    "created_at": m.get("created_at"),
                    "metrics": m.get("public_metrics", {}),
                }
                eng["mentions"].append(entry)
                print(f"  → @? said: {m['text'][:80]}")
            eng["last_mention_id"] = new_mentions[0]["id"]
        else:
            print("[reply-monitor] No new mentions.")

    # 3. Check metrics on our recent tweets
    state = json.loads(STATE_FILE.read_text()) if STATE_FILE.exists() else {}
    recent_tweets = [entry["tweet_id"] for entry in state.get("log", [])[-10:]]

    metrics_summary = []
    for tid in recent_tweets:
        data, err = get_tweet_metrics(tid)
        if data and "data" in data:
            m = data["data"].get("public_metrics", {})
            eng["tweet_metrics"][tid] = {
                "fetched_at": datetime.now(timezone.utc).isoformat(),
                **m
            }
            metrics_summary.append(
                f"  Tweet {tid}: ❤️{m.get('like_count',0)} 🔁{m.get('retweet_count',0)} 💬{m.get('reply_count',0)} 👁{m.get('impression_count',0)}"
            )

    if metrics_summary:
        print("[reply-monitor] Engagement metrics:")
        for line in metrics_summary:
            print(line)

    save_engagement(eng)

    # 4. Print compact summary for Telegram delivery
    total_mentions = len(eng["mentions"])
    total_tweets = len(eng["tweet_metrics"])
    top_tweet = max(
        eng["tweet_metrics"].items(),
        key=lambda x: x[1].get("like_count", 0) + x[1].get("retweet_count", 0),
        default=(None, {})
    )

    print("\n── SUMMARY ──")
    print(f"📊 Monitoring {total_tweets} tweet(s) | {total_mentions} total mention(s)")
    if top_tweet[0]:
        m = top_tweet[1]
        print(f"🏆 Best tweet {top_tweet[0]}: ❤️{m.get('like_count',0)} 🔁{m.get('retweet_count',0)} 👁{m.get('impression_count',0)}")


if __name__ == "__main__":
    main()
