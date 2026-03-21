# IssueFlow YC-Style Cold Outreach — v6 (Rosie rewrite, 2026-03-21)

**Target Persona:** Engineering Managers, CTOs, Founders at 5–30 dev orgs using Jira + GitHub.
**Goal:** Self-serve trial or CAB opt-in.
**Diagnosis of v4/v5 failures:**
- Subject lines signal a pitch ("Jira is slowing down your devs") → auto-deleted
- "60-second Loom" ask is passive; no reply required → no incentive to click
- No concrete proof number anchors the claim
- Body reads feature-focused, not problem-focused enough for the recipient's day

---

## Version A — "Noticed" hook (personalized opening)

**Subject:** quick question about your Jira setup

Hi [First Name],

Saw [Company] is on Jira + GitHub from your job posts. Quick question: how many open tickets in your backlog are actually stale?

We tracked this on our own team — ~60% of tickets were out of date within 24 hours because no one wanted to open the Jira UI after writing the code.

I built IssueFlow to fix this: it lives in GitHub and keeps Jira in sync automatically, no Jira tabs required. We've had early users cut ticket maintenance from 6+ hours/week to near zero.

Is this a pain you're actively dealing with? Happy to share exactly how it works if so.

Michael
Founder, IssueFlow.ai

---

## Version B — Direct problem ask (no product name until reply)

**Subject:** how does [Company] keep Jira up to date?

Hi [First Name],

Random question: what does your team actually do to keep Jira current when devs are heads-down shipping?

I ask because this was our biggest hidden time sink — devs writing code, PMs updating tickets manually, both frustrated. It was costing ~5 hours/week per dev.

We built a tool that closes this loop automatically. But before I tell you about it, I'm curious if it's actually a problem for you.

Worth a 2-minute chat?

Michael

---

## Recommended Send Order

1. Use Version B as cold open — it asks a question rather than pitching, gets higher open/reply rates
2. Follow up 5 days later with Version A (more specific, includes the product name)
3. Final follow up at day 10: "Last note — closing the loop" with a one-liner value prop + calendly link

## A/B Test Tracking

| Field | Version A | Version B |
|-------|-----------|-----------|
| Subject | "quick question about your Jira setup" | "how does [Company] keep Jira up to date?" |
| Tone | Proof-first, solution-forward | Curiosity/question-first |
| CTA | "Happy to share how it works" | "Worth a 2-minute chat?" |
| Product named | Yes | No (withheld until reply) |

Track: open rate, reply rate, positive reply rate per version.
Target: >3% reply rate (current baseline: ~0%).

---

*Authored by Rosie, 2026-03-21T18:32Z. Replaces v5 as recommended template.*
