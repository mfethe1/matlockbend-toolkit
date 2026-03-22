# JIRAFLOW SALES KIT & OUTREACH PACK

> **Status:** LOCKED (Pending Pricing Numbers)
> **Goal:** Secure 5 Beta Users -> 1 Paying Customer.

## 🔑 Key Placeholders (Fill Before Sending)
- `{STAGING_URL}`: `https://jira-agent-staging.up.railway.app` (Verify live)
- `{VALUE_MOMENT}`: "Ticket Triaged & Fixed in < 60 Seconds"
- `{STRIPE_FLOW}`: "No card required for trial" / "Beta pricing after trial"
- `{JIRA_PERMS}`: "Read/Write Issue Access Only (Zero Admin Rights Needed)"

## 🛤️ Booking Tracks

### Track A: "The 15-Minute Diagnostic" (Consultative)
**Best for:** CTOs, Eng Managers, Team Leads who feel the pain.
**Hook:** "I bet your backlog has tickets older than your newest hire."
**Script:**
> "Hey {NAME}, building something to kill Jira backlog rot.
>
> It’s an AI agent that lives in your Jira. You tag it, it investigates the ticket, checks the code, and drafts the fix.
>
> I'm looking for 5 engineering leaders to break it.
>
> Can I steal 15 mins to run it against your messiest project? If it doesn't triage a ticket perfectly in 60s, I'll buy you lunch.
>
> **Reply 'fix it' and I'll send the calendar link.**"

### Track B: "Watch Me Do It Live" (Show don't tell)
**Best for:** Developers, skeptical peers, "doers".
**Hook:** "Stop writing tickets. Just fix them."
**Script:**
> "Yo {NAME}, check this out: {STAGING_URL}
>
> It’s JiraFlow. Connects to your board + GitHub.
>
> I’m running a live demo on Wednesday. Want to see me clear 10 tickets in 10 minutes?
>
> No pitch, just watching an AI do the grunt work we both hate.
>
> **Claim your spot (capped at 10): [CALENDAR_LINK]**"

## 🎬 Live Demo Path (The Happy Path)
**Time Limit:** Keep strictly under **7 minutes**. Get to the "Value Moment" (Ticket Fixed) in < 2 mins.

1. **Login (30s):** Send user to `{STAGING_URL}` -> "Login with Jira". Point out the **granular permissions** (read-only where possible) to build trust.
2. **Connect (60s):** Select "Pro" (Trial) -> "Connect Jira" -> Select Project.
3. **The Magic (2 mins):** Go to `/dashboard/tickets`. Open a fresh ticket. Click "AI Triage".
4. **Result:** Watch the Jira comment appear in < 60s with root cause + code fix.
5. **The Close (30s):** "See that? That was 30 seconds. Your dev didn't even have to context-switch."

## 🛡️ Objection Handling (The "No" Matrix)

### 1. "Security / OAuth Fears"
**Objection:** "I can't give a random app access to my Jira/Repo."
**Rebuttal:**
> "Totally get it. We use granular scopes—**read:jira-work, write:jira-work, read:jira-user**. We never touch admin settings, and we don't store your code. The agent runs ephemerally. Check the scopes here: {JIRA_PERMS}."

### 2. "We already have a process for triage."
**Objection:** "My PM does that." / "We have a rotation."
**Rebuttal:**
> "Is it instant? Does your PM draft the code fix?
>
> JiraFlow doesn't just move tickets. It **investigates the root cause** in the code and proposes the solution. It turns 'Triage' from a meeting into a solved notification."

### 3. "Not another tool."
**Objection:** "I have too many dashboards."
**Rebuttal:**
> "Good news: This isn't a destination. It lives in Jira comments and Slack threads. You don't 'use' it; you just tag it when you're stuck."

### 4. "How is this different from [Competitor]?"
**Objection:** "Can't ChatGPT/Copilot/Jira AI do this?"
**Rebuttal:**
> "They suggest text. We suggest *fixes*.
>
> JiraFlow has **execution context**—it reads the repo, traces the stack trace, and identifies the root cause with proposed solutions. It's an investigator, not a chatbot."

### 5. "What happens to our data?"
**Objection:** "Do you train on my code?"
**Rebuttal:**
> "Zero retention.
>
> We process the ticket + code snippet in memory to generate the fix, then discard it. We do **not** train models on your IP. You own the inputs and the outputs."

### 6. "How much does this cost?" (3-Level Pricing Strategy)

**Level 1: Beta Availability (The "In" Door)**
**Response:**
> "We're currently in a private beta with special pricing for our first cohort of partners. We aren't locking anyone into long-term tiers yet—we want you to get value first."

**Level 2: The ROI Frame (Anchor)**
**Response:**
> "Think of it this way: If JiraFlow saves each of your engineers just **1 hour per week** on Jira admin work, that's ~4 hours/month. At a conservative **$100/hr developer cost**, that's **$400/mo per engineer** in recovered time. The tool pays for itself immediately."

**Level 3: The Close (Risk Reversal)**
**Response:**
> "There's no risk. You can **cancel anytime** if it stops delivering value. We're confident it will pay for itself in the first week."

**strong CTA:**
> "**Want me to set you up on staging today and you can tell me in 10 minutes if it's worth it?**"

## 🎯 Target List (Backup / Cold)
| Source | Context | Pain Point | Status |
|--------|---------|------------|--------|
| **HN User (Sep '25)** | Built "Jiratui" CLI | "Jira speed drives me crazy" | Ready |
| **r/ExperiencedDevs** | "Best Jira alternatives?" (Jan '26) | "I hate jira so much." | Ready |
| **r/agile** | "Bashing JIRA is nonsense" (Dec '24) | "Agile transformation muck up" | Ready |
| **r/jira** | "Why everybody hates Jira" (Apr '25) | Enterprise lockdown/clutter | Ready |
| **r/sysadmin** | "Good alternatives for IT" (Sep '25) | Complexity for non-devs | Ready |
| **r/atlassian** | "Alternatives before EOL" (Nov '25) | Data Center EOL / Bloat | Ready |
| **r/ProductManagement** | "Linear vs Jira" (Sep '25) | "Trade-off is bloat" | Ready |
| **r/dataengineering** | "Helping or slowing?" (Apr '25) | Configuration hell | Ready |
| **r/AskProgramming** | "Is Jira overkill?" (Mar '25) | "Care and feeding of Jira" | Ready |
| **r/cscareerquestions** | "Jira is killing me" (Mar '24) | "Glacial pace" | Ready |

## 🚀 Execution Checklist
1. [ ] Confirm Staging is 200 OK.
2. [ ] Verify Stripe Test Mode keys are set.
3. [ ] Get 10 names from Michael.
4. [ ] Customize scripts above.
5. [ ] **SEND.**
