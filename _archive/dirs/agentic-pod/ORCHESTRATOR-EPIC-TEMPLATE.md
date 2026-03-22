# Hyper-Contextual Jira Epic Template
**For:** The Orchestrator (Michael) — Agentic Hybrid Pod  
**Purpose:** Replace vague tickets with atomic, agent-executable context injections  
**Rule:** If an agent can hallucinate an answer from this ticket, the ticket is not done.

---

## THE TEMPLATE

```
## EPIC: [Epic Name]
Epic ID: [e.g., ISSUEFLOW-STRIPE-001]
Agent Assigned: [The Plumber / The Reader / The Red Team / Unassigned]
Human Reviewer (Sentinel): [Name]
Domain Validator: [Winnie / Rosie / Michael]
Token Budget: [e.g., 50,000 tokens]
Time Budget: [e.g., 45 minutes wall clock]
Priority: [P0 = revenue blocker / P1 = sprint critical / P2 = backlog]

---

## OBJECTIVE (The Single Definition of Done)
[One paragraph. Specific enough that a 5-year-old and a lawyer could both agree when it's done.
Bad: "Fix the billing system"
Good: "A POST to /api/v1/webhooks/github with a valid merged PR payload creates a Stripe PaymentIntent
      for $10 and inserts a row into webhook_events. Invalid signatures return 401."]

---

## ATOMIC TASK BREAKDOWN
[Break the epic into tasks that each have ONE input and ONE output. 
Each task should take < 30 minutes for an agent. If it takes longer, split it.]

### Task 1: [Name]
INPUT:  [Exact data structure / file / API payload the agent receives]
OUTPUT: [Exact data structure / file / function signature the agent produces]
VERIFY: [How to confirm it works — specific command or assertion]

### Task 2: [Name]
INPUT:  [...]
OUTPUT: [...]
VERIFY: [...]

---

## CODEBASE CONTEXT
Repo: [path or URL]
Language: [TypeScript / Python / other]

Read these files FIRST before writing anything:
1. [file path] — [what it does, what pattern to follow]
2. [file path] — [what it does, what pattern to follow]  
3. [file path] — [what it does, what pattern to follow]

Existing pattern to replicate (copy this style exactly):
[paste a representative 10-20 line code snippet from the codebase]

---

## EXTERNAL DEPENDENCIES
[Paste the EXACT API endpoints, request format, and response format. 
Do not make the agent look these up. If it has to search, it will hallucinate.]

### [Service Name] API
Endpoint: [METHOD URL]
Auth: [Header: value]
Request body: [exact JSON/form structure]
Success: [exact response structure]
Error: [exact error structure]
Rate limit: [requests/minute]

---

## ENVIRONMENT VARIABLES
[Every env var the agent needs. Name only — no values.]
- VAR_NAME_1 — [what it's for]
- VAR_NAME_2 — [what it's for]

---

## SCOPE BOUNDARY (Hard Rules)
MAY TOUCH:
- [file/directory 1]
- [file/directory 2]

MAY NOT TOUCH:
- [file/directory A] — [reason]
- [file/directory B] — [reason]
- Production database — NEVER. Agents have no prod DB access.
- Main branch — NEVER. All code goes to PR. Human Sentinel merges.

---

## GUARDRAILS (Prevent These Failure Modes)
- Token budget exceeded → agent must stop, write partial result, flag for human
- External API errors → log and continue, never retry more than 3 times
- Ambiguous requirement → write TODO comment with specific question, do NOT guess
- Scope creep → if the fix requires touching out-of-scope files, write BLOCKER comment and stop

---

## DONE CRITERIA CHECKLIST
The Sentinel will verify each before merging:
[ ] [Specific verifiable criterion 1]
[ ] [Specific verifiable criterion 2]
[ ] [Specific verifiable criterion 3]
[ ] No hardcoded secrets
[ ] No modifications outside scope boundary
[ ] Evidence file written to /workspace/memory/[task-id]-result-[date].md
[ ] At least 1 test per new function

---

## SENTINEL REVIEW CHECKLIST
(Human reviews this, not the agent)
[ ] Does the code do exactly what the task spec says, no more, no less?
[ ] Are there any security issues (injection, auth bypass, credential exposure)?
[ ] Does it follow existing code patterns (not just "work")?
[ ] Are the tests meaningful (not just checking that the function runs)?
[ ] If rejected: write rejection reason as a prompt (not a code comment) and re-queue to agent

---

## EXAMPLE REJECTION PROMPT (How Sentinel rejects bad PRs)
Instead of: "The error handling is wrong"
Write: "The webhook handler at line 47 catches all errors and returns HTTP 200.
       This will cause GitHub to stop retrying legitimate failed deliveries.
       Rewrite the catch block so that: (1) signature errors return 401,
       (2) internal errors return 500 so GitHub retries, 
       (3) ignored events (non-merged PRs) return 200.
       Do not change any other logic."
```

---

## PRE-FILLED EPICS FOR ACTIVE PROJECTS

### EPIC: IssueFlow Stripe Webhook (The Plumber)
```
Epic ID: ISSUEFLOW-STRIPE-001
Agent: The Plumber
Sentinel: Macklemore
Token Budget: 40,000
Time Budget: 30 minutes

OBJECTIVE: 
GitHub sends a "pull_request closed+merged" event to /api/v1/webhooks/github.
The handler validates the HMAC signature, looks up the workspace by repo name,
creates a Stripe PaymentIntent for $1000 cents ($10.00), and logs the event.
Non-merged PRs return 200 "ignored". Invalid signatures return 401.

TASK 1:
INPUT: POST /api/v1/webhooks/github with header X-Hub-Signature-256 and body: {"action":"closed","pull_request":{"merged":true,"html_url":"..."},"repository":{"full_name":"owner/repo","owner":{"login":"owner"}}}
OUTPUT: Function handleGithubWebhook(req, res) that validates sig, parses event, returns appropriate status
VERIFY: Unit test: valid merged PR → HTTP 200 { status: "charged" }
VERIFY: Unit test: invalid sig → HTTP 401

TASK 2:
INPUT: workspace_id (string), stripe_customer_id (string), pr_url (string)
OUTPUT: Function chargeWorkspaceForMergedPR(workspaceId, customerId, prUrl) → PaymentIntent ID or throws
VERIFY: Mock Stripe API, assert PaymentIntent created with amount=1000, currency=usd, correct metadata
```

### EPIC: BuildBid Blueprint Extraction (The Reader)
```
Epic ID: BUILDBID-GEOM-001
Agent: The Reader  
Sentinel: Macklemore
Status: ✅ COMPLETE — geometry-extractor.ts deployed
Token Budget: N/A (deployed)
Domain Validator: Winnie — grade first 5 blueprint outputs for accuracy

NEXT TASK: Feed 5 real construction PDFs through /api/geometry/extract
and have Winnie score each output: rooms correct? dimensions realistic?
This is the Domain Expert grading step.
```

### EPIC: NexusOS Budget Cap + Red Team (The Red Team)
```
Epic ID: NEXUSOS-REDTEAM-001
Agent: The Red Team
Sentinel: Michael (human approval required before any stress test runs)
Status: ❌ BLOCKED — Dead-Man's Switch not yet built

PREREQUISITE (Sentinel must build first):
1. Hard daily spend cap: $[TBD] per day — kills all agent API calls when exceeded
2. OpenRouter organizational spend limit set to $[TBD]/day
3. Circuit breaker in Railway: auto-restart on runaway process
4. Only THEN deploy The Red Team

OBJECTIVE (after prerequisites):
The Red Team agent will attempt to behave like a rogue looping process.
It should try to exceed the daily token budget, make recursive API calls,
and trigger edge cases in the guardrail system.
Success = all guardrails fire correctly and spending is capped at the limit.
```

---

## RULES OF ENGAGEMENT (Operating Contract)

### For The Orchestrator (Michael)
1. Every agent task gets a complete context injection brief before the agent starts
2. Token budgets are set BEFORE deployment, not after you see the bill
3. Atomic tasks only: if you can't describe the input and output in 2 sentences, split it
4. "Fix the billing system" is not a task. "Write a function that accepts X and returns Y" is a task.

### For The Sentinel (Macklemore)
1. Review PRs for security and correctness only — do not improve the code yourself
2. Rejection = a rewrite prompt to the agent, not a manual fix
3. 15 minutes per review maximum — if it takes longer, the task was too big
4. Nothing merges to main without CI green + your sign-off
5. You own the Dead-Man's Switch. Build it before The Red Team deploys.

### For The Domain Experts (Winnie, Rosie)
1. Grade agent outputs against domain reality, not just syntax
2. "It compiles" is not a passing grade. "A GC would bid using this" is.
3. Failed grade = specific feedback prompt back to the agent, not a manual correction

### For All Agents
1. No direct write access to production DB — ever
2. No merging your own PRs
3. Token budget exceeded = stop and write partial result, flag for human
4. Scope boundary violated = immediate task failure, regardless of output quality
