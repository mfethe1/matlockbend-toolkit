# Gateway Autoresearch Metrics

## Goal
Convert gateway/agentic quality into a score that can be compared between experiments.

Use a fixed evaluation window per experiment:
- **Fast loop:** 1 heartbeat cycle or 10-15 minutes
- **Reliability loop:** 1-6 hours
- **Slow loop:** 24 hours for low-frequency crons or overnight behavior

---

## Primary Scorecard

Each experiment is evaluated on 8 metrics. Lower is better unless noted.

| Metric | Target | Weight | Notes |
|---|---:|---:|---|
| Cron failure rate | lower | 20 | failed runs / total runs |
| Duplicate/NOOP rate | lower | 15 | repeated identical outputs / total outputs |
| Status staleness rate | lower | 10 | stale status files / total tracked agents |
| Evidence compliance | higher | 15 | completed runs with evidence / total completed runs |
| Mean recovery time | lower | 15 | median or mean minutes to recover from job/tool failure |
| Alert precision proxy | higher | 10 | useful alerts / total alerts sent |
| Tool success rate | higher | 10 | successful tool-backed automations / total tool-backed automations |
| Human-intervention rate | lower | 5 | manual rescue events / total experiments |

---

## Definitions

### 1) Cron failure rate
```text
cron_failure_rate = failed_cron_runs / total_cron_runs
```

### 2) Duplicate/NOOP rate
A NOOP/duplicate output is any repeated message or summary that conveys no new action, evidence, or state change.

```text
duplicate_noop_rate = repeated_noop_outputs / total_outputs
```

### 3) Status staleness rate
A status file is stale if it exceeds the freshness SLA for its lane.
Recommended initial SLA: **12h**.

```text
status_staleness_rate = stale_status_files / total_status_files_checked
```

### 4) Evidence compliance
A completed task or loop step must include at least one of:
- test result
- build output
- runtime verification
- file verification
- tool output with success evidence

```text
evidence_compliance = completed_items_with_evidence / total_completed_items
```

### 5) Mean recovery time
Measure from first failure detection to confirmed healthy state.

```text
mean_recovery_time_min = avg(recovery_complete_ts - failure_detected_ts)
```

### 6) Alert precision proxy
An alert is “useful” if it led to a fix, a real escalation, or a validated prevention action.

```text
alert_precision_proxy = useful_alerts / total_alerts
```

### 7) Tool success rate
```text
tool_success_rate = successful_tool_actions / total_tool_actions
```

### 8) Human-intervention rate
```text
human_intervention_rate = manual_rescues / total_experiments
```

---

## Composite Score

Normalize each metric to 0-100, then combine using weights.

### Positive metrics (higher is better)
- evidence compliance
- alert precision proxy
- tool success rate

### Negative metrics (lower is better)
- cron failure rate
- duplicate/NOOP rate
- status staleness rate
- mean recovery time
- human-intervention rate

Suggested initial score:

```text
gateway_score =
  20 * cron_reliability_score +
  15 * noop_control_score +
  10 * status_freshness_score +
  15 * evidence_score +
  15 * recovery_score +
  10 * alert_precision_score +
  10 * tool_success_score +
   5 * autonomy_score
```

Where each sub-score is normalized to 0.0-1.0 before weighting.

---

## Keep / Discard Rule

Keep an experiment only if all are true:
1. Composite score improves by a meaningful margin, suggested **>= 2 points**.
2. No safety boundary was crossed.
3. No holdout metric regressed materially.
4. Complexity added is justified by the gain.

Discard if any are true:
- score worsens
- score is flat but noise/complexity increases
- recovery time worsens materially
- human intervention requirement increases
- a hidden regression appears in holdout checks

---

## Holdout Metrics
These are not optimized directly; they exist to catch gaming.

- missed-incident count
- false-negative alert count
- user-visible confusion incidents
- repeated rollback count
- prompt instability incidents

If a holdout metric regresses, the experiment should normally be discarded even if the composite score went up.

---

## Suggested Data Sources
- cron run history
- session/tool logs
- status files
- memory/checkpoint artifacts
- proactive-inbox findings
- gateway health outputs

---

## Phase 1 Minimum Viable Metrics
If instrumentation is incomplete, start with just these 4:
1. cron failure rate
2. duplicate/NOOP rate
3. status staleness rate
4. evidence compliance

That is enough to run the first safe autoresearch loop without overengineering the measurement layer.
