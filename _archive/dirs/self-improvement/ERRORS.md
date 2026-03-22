# ERRORS.md

## Purpose
Track recurring failure patterns and anti-patterns to prevent recurrence.

## Format
- **Pattern**: What kind of error
- **First seen**: Date
- **Symptom**
- **Impact**
- **Fix pattern**
- **Owner**
- **Auto-detection rule**

## Recurring Error Patterns

### P1-001 — Runtime validation blocked by missing test deps
- **First seen**: 2026-02-24
- **Symptom**: Tests cannot run (`pytest not installed`), leaving landed code unverified.
- **Impact**: Claimed runtime proofs lack command evidence.
- **Fix pattern**: Fail fast and install dependencies in the proving environment; do not rely on compile-only checks.
- **Owner**: Lenny
- **Auto-detection rule**: grep for `No module named pytest` in CI and local run logs; route to blocker gate.

### P2-001 — Lane-lock contention not observed through test evidence
- **First seen**: 2026-02-24
- **Symptom**: Lane claim paths were implemented but not always proven in CI trace.
- **Impact**: Potential hidden deadlocks/dual-claim risk.
- **Fix pattern**: Add deterministic lane contention tests + runtime replay logs in each sweep.
- **Owner**: Lane-owning engineer
- **Auto-detection rule**: absence of `lane_contested` events in contention test output after lane-lock changes.

## Log of recent errors

> Add every failed sweep run here with exact command output snippets.
