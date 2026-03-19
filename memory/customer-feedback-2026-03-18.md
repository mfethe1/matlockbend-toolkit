# Customer Feedback Panel Report
**Date:** 2026-03-18 (Week 2 Rotation)
**Facilitator:** Macklemore (User Research Proxy)
**Edrive Status:** UNAVAILABLE — using local coordination paths

---

## BUILDBID — Marcus + Julie Panel

### What Shipped This Week (from BACKLOG)
- ✅ Clean-Slate Signup Onboarding (single guided sample, ONBOARD-001)
- ✅ Spreadsheet-style verification grid (EST-WF-01 in progress / partially shipped)
- ✅ QBO OAuth + Webhook route scaffolding
- ✅ AI Auto-Reconciliation script prototype
- ✅ Job Costing UI Dashboard scaffold
- 🔧 Subcontractor outreach persistence (Phase A in flight)
- 🔧 HITL proposal/approval gates (Phase B in flight)

---

### Marcus (GC Owner, 45, runs a $4M/yr general contracting business)
_"I've tried Buildertrend, CoConstruct, and Procore. They're all bloated. I just want something that gets out of my way."_

**Reaction to this week's ships:**

**Verification grid (EST-WF-01):**
> "Okay, *this* I can actually see myself using. I verify line items every single week and I'm doing it in a spreadsheet anyway. The fact that it stamps who verified what — that's going to save me arguments with my PM. But I need to be able to sort by unverified items only. Right now if I've got 200 line items, I'm not scrolling through the whole thing to find the 12 unverified ones."

**QBO Integration scaffold:**
> "QBO sync is table stakes. Every other tool claims it and it's always half-broken. I'll believe it when I see two-way sync actually working. Not impressed by scaffolding — ship the real thing or don't mention it."

**Onboarding sample:**
> "Having one clean sample estimate to poke around is actually smart. I've bailed on tools because the first thing you see is an empty screen with no idea what to do. This is better."

**Would you sign up?**
> "Not yet. I need to see subcontractor outreach actually work end-to-end. That's the biggest pain point for me — sending ITBs and tracking who responded. Right now that's entirely manual. If BuildBid solves that, I'm in."

**Objections:**
- QBO integration is scaffolding, not real — zero trust until it's live and tested
- No sort/filter on unverified items = verification grid is 60% of the value
- No mention of mobile — he's often checking things from a job site

---

### Julie (Project Coordinator, 32, works at a mid-size commercial GC)
_"My job is coordinating between the estimator, subs, and the project owner. Everything lives in email and spreadsheets and it's chaos."_

**Reaction to this week's ships:**

**Subcontractor outreach (Phase A — in progress):**
> "This is literally my whole job. Right now I maintain a contacts list in Excel, send ITBs by hand, and track responses in a color-coded spreadsheet. If BuildBid actually gives me a panel where I can see who got the invite, who responded, who passed — that changes my life. But it has to actually persist. I've seen tools where you send something and it disappears."

**HITL approval gates (Phase B — in progress):**
> "Honestly? I love this concept. Right now our estimator makes changes and sometimes I don't even know until the client complains. A proposal+approve flow would let me stay in the loop without becoming the bottleneck. But the UX has to be dead simple — one click to approve, not a five-step process."

**Verification grid:**
> "If this is keyboard-first, I'll actually use it. I hate clicking around. Tab-through verification with identity stamps is a genuine upgrade from what we do now."

**Would you sign up?**
> "Close. I'd put my team on a trial if subcontractor outreach persistence and the approval flow both ship. Those two together are worth switching for. Without both, I'm back to spreadsheets."

**Objections:**
- Phase A and B are "in progress" with no ship date — she can't commit to a tool that's half-done
- Needs multi-user team accounts (no mention of whether she can invite her estimator)
- Email integration (EST-WF-05) is P1, not P0 — that ordering frustrates her

---

## FERMWARE — Lab Director Panel

### What's In Scope (from fermware-demo)
FermWare is a bioprocess monitoring and control platform for fermentation workflows. Demo app includes real-time sensor dashboards, batch management, and controller interfaces.

### Dr. Patricia Chen (Lab Director, biotech CRO, 51)
_"We run 20–40 fermentation batches per month across 4 bioreactor scales. My problem is not running fermentations — it's the data hell afterward."_

**Reaction to FermWare's current demo:**

**Real-time monitoring dashboard:**
> "Okay, real-time monitoring is table stakes. Every bioreactor vendor has this built-in. What I actually need is *trend analysis across batches* — I want to see batch 47 vs batch 48 overlay so I can spot where they diverged. Does FermWare do that? Because if it does, that's actually useful."

**Batch management:**
> "Batch naming and metadata capture — fine. But my real question is: can I export this to our ELN? We use Benchling. If FermWare is a data island that doesn't connect to anything, I'm not interested. We have enough data islands."

**AI-assisted recommendations (if present):**
> "If there's an AI in here, I need to know it's trained on fermentation data, not just generic GPT. I'd pilot a closed-loop pH/DO control recommendation. But I'm not letting it touch a 500L run without six months of shadow mode first."

**Would you adopt it?**
> "I'd run a pilot on a 2L benchtop bioreactor. But FermWare needs to answer three questions before I even schedule a demo: (1) What's the ELN integration story? (2) Do you have 21 CFR Part 11 compliance for GMP batches? (3) Who owns our batch data if we cancel?"

**Objections:**
- No visible ELN/LIMS integration story = data island concern is a dealbreaker
- 21 CFR Part 11 / GMP compliance not mentioned = regulatory risk for her CRO clients
- Batch-to-batch overlay/comparison not clearly present in demo
- Data sovereignty concern (cloud-hosted bioprocess data is sensitive)

---

## SOCIAL ENGINE (CortexContent) — Growth Marketer Panel

### What's In Scope (from seo-social-app README)
CortexContent: AI-powered social content generation + scheduling. Brand voice learning, Twitter/LinkedIn publishing, BullMQ queue, analytics dashboard.

### Tyler Rhodes (Growth Marketer, 29, early-stage SaaS startup)
_"I manage social for 3 brands simultaneously. I need volume and consistency — I don't have time to write 15 posts a week from scratch."_

**Reaction to CortexContent's current feature set:**

**Brand voice learning:**
> "This is the differentiator. Every content tool does AI generation. But if it can actually learn MY brand voice — not just sound generic — that's the reason I switch. But I need to test it. Show me: I give you 10 of my past posts, you generate 3 new ones, and I'll tell you if it sounds like me. That's the demo I want."

**Multi-platform (Twitter + LinkedIn):**
> "Two platforms isn't enough for my clients. I need Instagram and at minimum I need the content to be adapted per-platform — not the same text copy-pasted. Twitter is conversational, LinkedIn is professional, Instagram is visual-first. Does it adapt the tone?"

**Scheduling queue:**
> "BullMQ-backed queue sounds solid on the backend but I don't care about that. I care about: does the scheduling UI show me a visual calendar? Can I drag and drop? Can I bulk-schedule a week in one shot?"

**Analytics dashboard:**
> "If the analytics don't connect to native platform metrics — actual reach, impressions, clicks — I already have that in Sprout Social. I need something that tells me which AI-generated posts performed better so I can train the model. That's the loop I actually want."

**Would you sign up?**
> "Free trial, yes. Paid, only if brand voice is demonstrably better than Buffer's AI Assist after a 2-week test. Right now this sounds like another AI social tool. I need the brand voice thing to actually work or I'm not moving off my current stack."

**Objections:**
- Only Twitter + LinkedIn; no Instagram = misses a key platform for most growth marketers
- No visual calendar scheduling UI mentioned — this is expected by every social tool user
- Analytics doesn't close the AI performance loop (which posts trained the voice better?)
- No mention of team collaboration features (he manages 3 brands, needs shared access)

---

## CROSS-PRODUCT SYNTHESIS

### 🟢 Top 3 Positive Signals

1. **BuildBid verification grid resonates hard.** Both Marcus and Julie immediately saw it as a genuine upgrade from their current Excel workflows. The identity-stamped audit trail is a genuine differentiator — not just a feature, a trust mechanism for multi-person estimate workflows.

2. **SubCon outreach is the biggest job-to-be-done for BuildBid.** Both personas named it independently as the workflow they'd switch for. Phase A + B shipping together is a potential conversion event. This is the "if you build this, I sign up" moment.

3. **CortexContent's brand voice learning is a real hook.** Tyler acknowledged it as the differentiator in a crowded market. If the demo shows genuine brand voice replication from historical posts, it's a compelling trial driver — distinct from Buffer, Hootsuite AI, and generic ChatGPT wrappers.

---

### 🔴 Top 3 Objections / Friction Points

1. **BuildBid: In-progress features with no ship dates kill conversion.** Both Marcus and Julie said "close, but not yet" — and the reason is that the things they actually care about (SubCon outreach, HITL approval) are listed as in-progress with no ETA. Half-done features shown to customers reduce trust. Either ship them or don't mention them.

2. **FermWare: Zero integration story = data island dealbreaker.** Dr. Chen's first question was ELN/LIMS integration (Benchling). The second was 21 CFR Part 11. Neither is visible in the demo. A biotech CRO will not adopt a bioreactor data platform that doesn't answer regulatory and interoperability questions upfront. This needs a dedicated "Compliance + Integration" section in the product.

3. **CortexContent: Instagram gap and no visual calendar are table-stakes misses.** Growth marketers expect at minimum Twitter + LinkedIn + Instagram, and they expect a visual drag-and-drop calendar. Missing Instagram is a 30%+ market miss. Missing a visual calendar means Tyler won't demo it to his clients.

---

### 🛠 Recommended P0 Fix (Customer Perspective)

**BuildBid — Ship SubCon outreach Phase A to production this week.**
The ITB invite persistence + status history timeline (A2 + A3) is the single feature that would convert both Marcus and Julie from "interested" to "trial." It's in progress. Clear the runway and ship it. Every week it stays "in progress" is a week those customers stay on spreadsheets.

**FermWare — Add a "Compliance & Integration" section to the demo/landing page before any outbound.**
Before any CDMO or CRO demo, FermWare needs answers to: (1) ELN/LIMS integration (Benchling at minimum), (2) 21 CFR Part 11 compliance posture, (3) data sovereignty/hosting SLA. This isn't a feature sprint — it's a pre-sales artifact. Write the page first, then validate with real lab directors.

**CortexContent — Add Instagram support and a visual calendar as the next sprint priority.**
These are not differentiators; they are the price of admission for growth marketers. Without them, the product can't be demoed to clients. Unblock the trial funnel by shipping the two most-expected features.

---

## Session Metadata
- **Rotation applied:** Week 2 (Marcus + Julie / Lab Director / Growth Marketer)
- **Edrive:** UNAVAILABLE — report written to local coordination memory
- **Next rotation:** Week 3 (Tyler + Sarah / QA Manager / Founder)
- **Next scheduled:** 2026-03-25 14:00 ET
