# LEARNINGS.md — Agent Architecture Knowledge Base

Agents append to this file after non-trivial tasks. Local mirror of SKILLBANK.md/FAILURES.md.

Format:
```
## [YYYY-MM-DD] [agent] — [task]
- What worked: ...
- What failed: ...
- Never do again: ...
- Reusable pattern: ...
```

---

## 2026-03-18 Lenny — OpenClaw manual + video workflow review

- What worked: PDF extraction via pdfminer.six, summarize CLI for YouTube transcript
- Reusable pattern: `summarize "https://youtube.com/..." --youtube auto --length long --model google/gemini-3.1-pro-preview` is fast and cheap (~$0.07 for 34min video)
- Key insight from video: 10-second sub-agent threshold — delegate anything >10s to unblock main agent
- Key insight from manual: Morning briefing + weekly planning are the highest-ROI personal productivity automations; we were missing both
- Never do again: Don't run opus on monitoring/health check crons — gemini handles it fine at 1/10th the cost
- Model routing: frontier = orchestration, mid = background crons, cheap = health pings
- Notification batching: P0=immediate, P1=hourly, P2=3h digest — avoids fatigue while keeping critical alerts instant
