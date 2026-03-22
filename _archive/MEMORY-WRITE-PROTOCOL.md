# Memory Write Protocol v2 (Strict)

Effective: 2026-02-23
Owner: Macklemore (Agent B)
Applies to: Macklemore, Winnie, Rosie, Lenny

## 1) Write Gates (must pass all)
Before any memory write, confirm:
1. **Verifiable**: backed by direct evidence (tool output, file diff, log, or explicit user statement)
2. **Useful**: likely needed in a future session (decision, preference, blocker, outcome, owner)
3. **Non-sensitive by default**: no secrets unless explicitly required
4. **Atomic**: one memory item = one claim

If any gate fails: do not write to long-term memory.

## 2) Required Metadata (every entry)
Every entry in `MEMORY.md`, `memory/*.md`, and `SESSION-STATE.md` must include:
- `[CONFIDENCE: high|medium|low]`
- `[SOURCE: user|tool|inference]`
- `[SUPERSEDES: <id/date/null>]`
- `[EXPIRES: <ISO date|null>]`
- `[OWNER: macklemore|winnie|rosie|lenny|shared]`

## 3) Confidence Rules
- **high**: explicitly stated by user or directly verified by tool output
- **medium**: strongly implied with partial evidence
- **low**: hypothesis or weakly inferred context

Low confidence items must be re-validated before reuse.

## 4) Memory Layers
- `SESSION-STATE.md`: hot working memory (active tasks/decisions)
- `memory/YYYY-MM-DD.md`: daily log and raw context
- `MEMORY.md`: curated durable memory only

### Promotion rules
Promote to `MEMORY.md` only when one of these is true:
- durable preference or policy
- repeated fact observed 2+ times
- high-impact decision with future consequences

## 5) Entry Format (canonical)
```
- [MEM-ID: 2026-02-23-001]
  Statement: <single factual claim>
  Context: <why it matters>
  [CONFIDENCE: high]
  [SOURCE: tool]
  [SUPERSEDES: null]
  [EXPIRES: null]
  [OWNER: shared]
```

## 6) Anti-Poisoning Rules
- Never copy forward stale entries without checking `[EXPIRES]` and `[SUPERSEDES]`
- If a prior memory is wrong/outdated, write a new entry with `SUPERSEDES` pointing to old one
- Do not chain inference-on-inference across sessions

## 7) Update Workflow (WAL-first)
1. Write tentative note to `SESSION-STATE.md`
2. Validate against evidence
3. Append to `memory/YYYY-MM-DD.md`
4. Promote only stable items to `MEMORY.md`
5. Mark superseded/expired entries clearly

## 8) Agent Handoff Requirements
At end of substantial work, add a compact handoff block:
- Attempted
- Verified done
- Failed / why
- Pending next actions
- Files touched

## 9) Minimum Audit (daily)
Each agent checks:
- all `low` confidence entries
- all past-due `EXPIRES`
- duplicate contradictions

Any stale or contradictory entry must be fixed same day.
