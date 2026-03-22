# Gateway Autoresearch Program

## Decision Question
How do we improve the gateway agentic setup through autonomous iteration **without** increasing operational risk or prompt chaos?

## Experiment Unit
Each experiment must be:
- one hypothesis
- one scoped change
- one evaluation window
- one keep/discard decision

No bundled changes.

## Allowed Mutation Surfaces — Phase 1
- `SOUL.md`
- `HEARTBEAT.md`
- repo-level `AUTORESEARCH.md` files
- anti-NOOP cron wording / schedule tuning
- status freshness rules
- evidence-gating phrasing
- retry/backoff constants in safe internal scripts
- alert dedupe and escalation wording

## Forbidden Mutation Surfaces
- secrets
- auth
- billing
- sender/recipient permissions
- external-public posting logic
- destructive delete flows
- unrestricted gateway config
- anything without a clean rollback path

## Experiment Lifecycle

### 0. Preflight
Before an experiment begins:
- work from a reversible state
- record current baseline metrics
- confirm exact files/surfaces in scope
- define expected improvement and invalidation condition

### 1. Hypothesis
Use this template:

```md
Hypothesis:
If we change <X>, then <metric Y> should improve because <reason>.

Success threshold:
<e.g. duplicate/NOOP rate drops by 20% with no increase in missed incidents>

Invalidation:
<e.g. alert precision falls, or evidence compliance drops>
```

### 2. Mutation
Make the smallest possible change that tests the hypothesis.
Prefer:
- tighter prompts
- clearer escalation rules
- fewer repeated retries
- narrower cron triggers
- explicit evidence requirements

### 3. Evaluation Window
Use one of:
- **Fast:** 10-15 minutes or 1 heartbeat cycle
- **Medium:** 1-6 hours
- **Slow:** overnight / 24h

Keep experiments comparable by reusing the same window for the same class of change.

### 4. Scoring
Use `METRICS.md`.
Record:
- baseline metrics
- post-change metrics
- delta
- keep/discard
- rollback reason if discarded

### 5. Promotion Decision
**Keep** only if:
- score improves
- no holdout metric regresses
- complexity cost is acceptable

**Discard** if:
- score is worse
- score is flat but complexity/noise rose
- regression is found in holdout metrics

### 6. Logging
Every experiment should leave behind a markdown artifact with:
- experiment id
- owner
- hypothesis
- change made
- eval window
- baseline
- result
- keep/discard
- next idea

---

## Simplicity Criterion
Borrowed directly from the best part of Karpathy's loop:
- a tiny gain with ugly complexity is usually not worth keeping
- a tiny gain with simpler code or prompts is worth keeping
- equal performance with materially simpler behavior is a win

## Safety Rules
- one live experiment per surface
- automatic revert path required
- no concurrent prompt mutations on the same file
- holdout metrics checked before promotion
- human review required before expanding mutation scope beyond Phase 1

## Suggested Early Experiments
1. suppress repeated identical cron summaries
2. enforce evidence blocks in completion messages
3. reduce stale-status incidents with tighter freshness checks
4. reduce noisy overnight pulses
5. cap useless retries on already-known failures

## Phase 1 Exit Criteria
We can expand scope when we have at least:
- 10 completed experiments
- >= 70% discard/keep decisions made from measured evidence, not vibes
- no safety incident caused by the loop
- observable improvement in at least 3 of the 4 minimum viable metrics
