#!/usr/bin/env python3
"""
X/Twitter Auto-Poster for JiraFlow/IssueFlow
Posts from a rotating queue 3x/day using Twitter API v2 OAuth 1.0a
AI-improved before every post via Anthropic API.
"""

import os
import sys
import json
import time
import random
import hashlib
import hmac
import base64
import urllib.parse
import urllib.request
from datetime import datetime, date
from pathlib import Path

# Import AI improver (same directory)
sys.path.insert(0, str(Path(__file__).parent))
from x_ai_improver import improve_tweet

# ── Config ──────────────────────────────────────────────────────────────────
SCRIPT_DIR = Path(__file__).parent
STATE_FILE = SCRIPT_DIR / "x_post_state.json"

CONSUMER_KEY    = "JO4W83UvzVGpQgU1uCBL2MBhF"
CONSUMER_SECRET = "xGUOxKsGTFcdiKZ80wWZ4IMfQMdaVR9iRLo8V4xQY32lZjI9QB"
ACCESS_TOKEN    = "1931415117490495488-CJEtYPI7hl3GBUwL9vknGHsnEMIQmP"
ACCESS_SECRET   = "AjueRxSJFskXMlTTB9d7acm2yoHjOvZASy3PWjndZu52H"

# ── Tweet Queue ──────────────────────────────────────────────────────────────
TWEETS = [
    # Pain Points
    '"Hey, did you update the Jira ticket?" is the sentence that kills productivity faster than a segfault. 💀 Stop asking. Automate it. #DevOps #Jira',
    'The unspoken rule of software engineering: If it\'s not in Jira, it didn\'t happen. Even if the code is merged and deployed to prod. 🙃 #TechLife',
    'POV: It\'s Friday at 4 PM. You merged 3 PRs this week. Your Jira board says you did nothing. Panic sets in. 📉 #DeveloperProblems',
    'Context switching cost: 23 minutes.\nTime to update a Jira ticket: 2 minutes.\nActual cost: 25 minutes.\nMultiply by 5 tickets/day.\nThere goes your deep work. ✌️ #Productivity',
    '"I love manually dragging cards across a kanban board," said no developer ever. Let the robots do the admin work. 🤖 #Automation',
    # Educational
    'Pro tip: Include the Jira ticket key (PROJ-123) in your branch name. Most integration tools pick it up automatically. No extra typing needed. 💡 #GitTips',
    'If your definition of "Done" relies on a human remembering to click a button, your definition is broken. Automate your DoD. #Agile',
    'True or False: Your PM should be the one updating Jira.\nFalse. The SYSTEM should be updating Jira based on the CODE. 🤯 #EngineeringManagement',
    'A healthy engineering culture values flow state above all else. Protect your makers\' time. Automate the administrative overhead. #Leadership',
    'GitHub Actions are powerful, but maintaining custom YAML just to sync status updates is a hidden tax on your DevOps team. Use purpose-built tools. #DevOps',
    # Product / Promo
    'Stop being a Jira Janitor. Let IssueFlow handle the clean-up while you focus on shipping features. Try it free → https://issueflow.ai 🧹',
    'We built IssueFlow because we hated updating tickets. Now, our board updates itself the second a PR is merged. It feels like magic. ✨ https://issueflow.ai',
    'Integrate GitHub & Jira in < 5 minutes. No credit card required. Just pure automation bliss. 😍 https://issueflow.ai',
    'Meet IssueFlow: The missing link between your code and your project management. Seamless, bi-directional sync for Jira & GitHub. 🚀 https://issueflow.ai',
    '"IssueFlow saved our team 20 hours a week." Imagine what you could build with 20 extra hours. ⏱️ https://issueflow.ai',
    # Engagement
    'Be honest: How accurate is your Jira board right now?\n A) 100% perfect (Liar)\n B) Mostly accurate\n C) A complete dumpster fire 🔥\nReply below 👇 #DevLife',
    'What\'s the most annoying part of your dev workflow?\n1. Meetings\n2. Jira updates\n3. Code reviews\n4. Waiting for CI\nVote! 🗳️',
    'Tag a developer who always forgets to move their tickets to "Done." We\'ll send them a link to IssueFlow. 😂 #DevLife',
    'If you could automate one part of your job (besides coding), what would it be? 👇',
    'Tabs or Spaces?\nVim or Emacs?\nJira or Trello?\n(Trick question: The answer is "Anything that automates itself.") 😉 #DevHumor',
    'Your PR is merged. CI is green. Jira still says "In Progress."\nWhy are we doing manual status updates in 2026? 🤨 #DevOps',
    'Real question: what wastes more dev time each week?\nA) Standups\nB) Jira busywork\nC) Flaky CI\nD) Context switching\nDrop your vote 👇',
    'We don\'t need another dashboard. We need fewer manual clicks between GitHub and Jira. That\'s the whole thesis behind IssueFlow. ⚡ https://issueflow.ai',
    'If your sprint board needs a weekly "cleanup day," it\'s not a process problem—it\'s an automation problem. 🧹 #EngineeringManagement',
    'Hot take: The best Jira workflow is the one devs barely notice because updates happen automatically from code events. 🤖 #Productivity',
]

# ── OAuth 1.0a ───────────────────────────────────────────────────────────────
def oauth_header(method, url, params, consumer_key, consumer_secret, token, token_secret):
    oauth_params = {
        "oauth_consumer_key": consumer_key,
        "oauth_nonce": base64.b64encode(os.urandom(32)).decode().rstrip("="),
        "oauth_signature_method": "HMAC-SHA1",
        "oauth_timestamp": str(int(time.time())),
        "oauth_token": token,
        "oauth_version": "1.0",
    }
    all_params = {**params, **oauth_params}
    sorted_params = "&".join(
        f"{urllib.parse.quote(k, safe='')}={urllib.parse.quote(v, safe='')}"
        for k, v in sorted(all_params.items())
    )
    base_string = "&".join([
        method.upper(),
        urllib.parse.quote(url, safe=""),
        urllib.parse.quote(sorted_params, safe=""),
    ])
    signing_key = f"{urllib.parse.quote(consumer_secret, safe='')}&{urllib.parse.quote(token_secret, safe='')}"
    signature = base64.b64encode(
        hmac.new(signing_key.encode(), base_string.encode(), hashlib.sha1).digest()
    ).decode()
    oauth_params["oauth_signature"] = signature
    header = "OAuth " + ", ".join(
        f'{urllib.parse.quote(k, safe="")}="{urllib.parse.quote(v, safe="")}"'
        for k, v in sorted(oauth_params.items())
    )
    return header

# ── State Management ──────────────────────────────────────────────────────────
def load_state():
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text())
    return {"posted_indices": [], "last_post_date": None, "total_posts": 0}

def save_state(state):
    STATE_FILE.write_text(json.dumps(state, indent=2))

def pick_next_tweet(state):
    posted = set(state.get("posted_indices", []))
    available = [i for i in range(len(TWEETS)) if i not in posted]
    if not available:
        # Full cycle complete - reset
        state["posted_indices"] = []
        available = list(range(len(TWEETS)))
        print("[auto-poster] Full cycle complete — resetting queue.")
    idx = random.choice(available)
    return idx

# ── Post to X ────────────────────────────────────────────────────────────────
def post_tweet(text):
    url = "https://api.twitter.com/2/tweets"
    body = json.dumps({"text": text}).encode("utf-8")
    header = oauth_header(
        "POST", url, {}, CONSUMER_KEY, CONSUMER_SECRET, ACCESS_TOKEN, ACCESS_SECRET
    )
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Authorization": header,
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read()), None
    except urllib.error.HTTPError as e:
        return None, f"HTTP {e.code}: {e.read().decode()}"
    except Exception as e:
        return None, str(e)

# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    slot = sys.argv[1] if len(sys.argv) > 1 else "unknown"
    print(f"[auto-poster] Running — slot={slot} time={datetime.now().isoformat()}")

    state = load_state()
    idx = pick_next_tweet(state)
    draft_text = TWEETS[idx]

    # ── AI Improvement Step ──────────────────────────────────────────────────
    # Load recent engagement context to help the AI learn what resonates
    engage_file = Path(__file__).parent / "x_engagement_log.json"
    context = ""
    if engage_file.exists():
        try:
            eng = json.loads(engage_file.read_text())
            metrics = eng.get("tweet_metrics", {})
            if metrics:
                top = sorted(metrics.items(), key=lambda x: x[1].get("like_count", 0), reverse=True)[:3]
                context = "Top performing tweets by likes: " + "; ".join(
                    f"Tweet {tid} — {m.get('like_count',0)} likes, {m.get('impression_count',0)} impressions"
                    for tid, m in top
                )
        except Exception:
            pass

    print(f"[auto-poster] Draft #{idx}: {draft_text[:60]}...")
    improved_text = improve_tweet(draft_text, context)
    if improved_text != draft_text:
        print(f"[auto-poster] 🤖 AI improved: {improved_text[:60]}...")
    tweet_text = improved_text
    # ────────────────────────────────────────────────────────────────────────

    result, err = post_tweet(tweet_text)

    if err:
        print(f"[auto-poster] ERROR: {err}")
        sys.exit(1)

    tweet_id = result.get("data", {}).get("id", "unknown")
    print(f"[auto-poster] ✅ Posted! Tweet ID: {tweet_id}")

    state["posted_indices"].append(idx)
    state["last_post_date"] = date.today().isoformat()
    state["total_posts"] = state.get("total_posts", 0) + 1
    state.setdefault("log", []).append({
        "date": datetime.now().isoformat(),
        "slot": slot,
        "tweet_id": tweet_id,
        "draft_preview": draft_text[:80],
        "final_preview": tweet_text[:80],
        "ai_improved": tweet_text != draft_text,
    })
    save_state(state)

if __name__ == "__main__":
    main()
