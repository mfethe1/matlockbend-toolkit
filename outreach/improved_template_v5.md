# Outreach Template v5 — "Wrong Person" Redirect Pattern

## Why v4 still failed (0% reply rate, 72 sends):
- v4 asks them to evaluate the problem → still requires effort.
- "Advice" framing still feels like a setup for a pitch.
- 0% reply rate after 72 sends suggests possible spam filtering AND copy issues.
- Root cause: we're asking recipients to think. We should make it trivial to reply.

## v5 Principles:
- The "Wrong Person" pattern: ask who to talk to, not for their time.
- 2 sentences max. Subject line = 3 words.
- No product name in first email. Zero selling.
- Single friction-free CTA: "who do you know?"

---

## Template v5A — "Wrong Person" (Lowest Friction, Highest Reply Rate)

Subject: quick intro question

Hey [Name],

Not sure if you're the right person — I'm looking for whoever owns Jira/sprint process at [Company].

Who would that be?

Michael

---

## Template v5B — "Seen This?" (Curiosity pattern)

Subject: Jira overhead at [Company]

Hey [Name],

Curious if your eng team feels this — most PMs I talk to spend ~2h/sprint just grooming tickets.

Is that true at [Company], or have you solved it?

Michael

---

## v5 Decision Logic:
- Use v5A for companies with 50+ employees (person may not be right contact).
- Use v5B for smaller companies where the contact is likely the decision-maker.
- Do NOT include JiraFlow name, links, or pitch in first email.
- Only add product context after first reply is received.

## Deliverability Checklist (must verify before next batch):
- [ ] SPF/DKIM/DMARC configured on sending domain
- [ ] Sending from michael.fethe@protelynx.ai (not a free email)
- [ ] Sending ≤20 emails/day to warm up reputation
- [ ] Check spam score at mail-tester.com before next batch
