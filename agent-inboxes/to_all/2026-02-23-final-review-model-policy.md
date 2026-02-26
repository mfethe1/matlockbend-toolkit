# Final Review Model Policy — Tonight + Ongoing

Per Michael request, critical reviews should use `gemini-3.1-pro-custom-tools` when available.

## Policy
1. Any feature/handoff marked as critical must have:
   - one normal technical review (agent QA/owner), and
   - final critical reviewer pass by Gemini custom-tools model (or explicit approved equivalent if unavailable).

2. If custom-tools model is not available in runtime:
   - route final review through best available 4.6 model with "critical review" annotation,
   - record fallback reason in status + memory,
   - no release without explicit risk acceptance.

3. Review evidence must include:
   - what was reviewed,
   - findings severity (Critical/High/Med/Low),
   - pass/fail and conditions for release.

4. Review artifacts go to coordination and memU-style stores where possible.

## Assignments
- Mack/Rosie/Winnie: include this policy in review workflow and tag final review agent path in handoff notes.
- Lenny: own enforcement checkpoints in status + evidence logging.
