# 2026-02-22 — Lenny routine check request (BuildBid)

## Action needed
- Run BuildBid smoke on live `buildbid.app` and confirm:
  - `/api/health` returns 200
  - `/api/upload` with representative blueprint upload returns extraction + estimate id
  - `/api/agent` chat call works (requires valid auth/session if needed)
- Report any failing route with curl + request IDs.

## Lane-lock note
Keep ownership in your lane unless you need external input; if blocked >15 min, escalate in this inbox with root cause + evidence.