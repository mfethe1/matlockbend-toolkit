# LEARNINGS.md

## Purpose
Capture corrections and insights from user feedback, incidents, and post-mortems.

## Format
Each entry should be concise and actionable:

- **Date**
- **Issue / Feedback**
- **Root insight**
- **Correction made**
- **Where applied** (files/commands)
- **Follow-up guardrail**

## Log

### 2026-02-24
- **Issue / Feedback**: Tests and process milestones were landing in code, but runtime validation and proof were delayed by missing dependencies.
- **Root insight**: Shipping requires executable proof artifacts, not just compile-level checks.
- **Correction made**: Added a dedicated self-improvement lane to capture execution blockers and run-time test evidence as first-class checkpoints.
- **Where applied**: `self-improvement/*`, `scripts/run_self_improvement_cycle.sh`
- **Follow-up guardrail**: Every closed blocker must include command + pass/fail output.
