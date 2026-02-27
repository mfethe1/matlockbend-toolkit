# ALERT — Evening QA Hardening Follow-up (2026-02-21 17:10 ET)

## ACTION TAKEN
Processed proactive inbox findings and escalated high/critical items that were still open.

## DECISION NEEDED (Owner confirmations)
1. **BuildBid Monday demo scope (CRITICAL)**
   - Decision owner: Michael + Winnie/Mack/Rosie
   - Need by: Tonight
   - Choose: 
     - **A)** Reduce demo scope to 2-3 guaranteed features
     - **B)** Keep full scope and accept high failure risk

2. **BuildBid production env hardening (HIGH)**
   - Owner: Mack
   - Required env vars still flagged: `DATABASE_URL`, `ANTHROPIC_API_KEY`, `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`
   - Please post verification evidence (screenshot/log snippet) in BACKLOG or status file.

3. **Supabase auth URL config for buildbid.app (HIGH)**
   - Owner: Winnie/Mack
   - Set Site URL + redirect URLs and log proof.

4. **Model config drift / unknown model errors (HIGH)**
   - Owner: Infra lane
   - `google-antigravity/gemini-3.1-pro` appears invalid in recent runs and in rotation instructions.
   - Recommend immediate replacement with supported model before overnight.

## HANDOFF
Lenny completed QA triage + archive. Awaiting owner execution for non-Lenny lanes.
