#!/usr/bin/env python3
"""
AI Tweet Improver — calls Anthropic API to punch up a draft tweet
before it goes live. Returns the improved text (≤280 chars).
"""

import json
import urllib.request
import urllib.error
import sys

ANTHROPIC_API_KEY = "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"
MODEL = "claude-haiku-4-5"  # fast + cheap for tweet improvement

SYSTEM_PROMPT = """You are a sharp B2B SaaS copywriter specializing in developer-focused Twitter/X content.
Your job: take a draft tweet about IssueFlow/JiraFlow (an AI tool that auto-updates Jira from GitHub activity)
and return ONE improved version that is:
- More punchy, specific, or funny (pick whichever applies)
- Under 280 characters (count carefully)
- Retains any URLs, hashtags, or emojis from the original unless they hurt the tweet
- Does NOT start with "I" or sound like an AI wrote it
- Keeps developer/engineering audience tone (pragmatic, slightly snarky)
Return ONLY the improved tweet text. No explanation, no quotes around it."""


def improve_tweet(draft: str, context: str = "") -> str:
    """
    Call Anthropic to improve a tweet draft.
    Returns improved text or original if API fails.
    """
    user_msg = f"Draft tweet:\n{draft}"
    if context:
        user_msg += f"\n\nContext (recent engagement data):\n{context}"

    payload = {
        "model": MODEL,
        "max_tokens": 300,
        "system": SYSTEM_PROMPT,
        "messages": [{"role": "user", "content": user_msg}],
    }

    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps(payload).encode(),
        headers={
            "x-api-key": ANTHROPIC_API_KEY,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read())
            improved = data["content"][0]["text"].strip()
            # Safety: never exceed 280 chars
            if len(improved) > 280:
                improved = improved[:277] + "..."
            return improved
    except Exception as e:
        print(f"[ai-improver] WARNING: API call failed ({e}), using original draft.", file=sys.stderr)
        return draft


if __name__ == "__main__":
    # Quick test
    test = 'Stop being a Jira Janitor. Let IssueFlow handle the clean-up while you focus on shipping features. Try it free → https://issueflow.ai 🧹'
    print("Original:", test)
    print("Improved:", improve_tweet(test))
