# Outreach Status — 2026-03-16 23:30 UTC

## Current State
- Ops score: 5.0/100 (RED)
- Follow-ups due: **8 queued, awaiting send approval**
- Total sent: 180 | Reply rate: 0.00% (reply tracking may need check)
- Send velocity: active (7.98h since last send)
- Pipeline: ACTIVE, LOW risk

## Queue (ready to send)
1. hello@trundl.com — Trundl, Inc.
2. info@cprime.com — Cprime
3. info@k15t.com — K15t
4. info@clearvision-cm.com — Clearvision
5. info@bigbang.agency — BigBang
6. contact@arzion.com — Arzion
7. info@communardo.de — Communardo
8. info@go2group.com — Go2Group

## To Execute
```bash
cd /Users/mfethe/openclaw-shared/workspace && python3 outreach/run_followups.py --send
```

## Health
- Pipeline scripts: ✅ all passing
- memU: unreachable (Railway app not found — may need redeploy)
- Alert: LOW_REPLY_RATE — verify reply check is reading correct inbox
