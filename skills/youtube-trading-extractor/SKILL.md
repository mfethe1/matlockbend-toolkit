---
name: youtube-trading-extractor
description: Extract structured trading rules and claims from YouTube links (watch/shorts) using timedtext captions and optional audio transcription fallback. Use when a user shares YouTube strategy videos and asks for actionable setup extraction, claim validation, or conversion into testable rule sheets.
---

# YouTube Trading Extractor

1. Run:
   - `python3 /home/michael-fethe/.openclaw/workspace/skills/youtube-trading-extractor/scripts/extract_youtube_trading.py <url1> <url2> ...`

2. If captions are unavailable:
   - Ask for timestamps/screenshots, or
   - Re-run with optional audio mode if `AUDIOPOD_API_KEY` and `AUDIOPOD_TRANSCRIBE_URL` are configured.

3. Convert output into:
   - strategy rules (entry/exit/risk)
   - testability score
   - red flags (survivorship/cherry-picking/unverifiable claims)

4. Post a concise group summary plus the next concrete step (paper-test/backtest harness).