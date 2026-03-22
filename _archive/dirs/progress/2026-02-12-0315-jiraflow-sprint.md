# 15-Minute Sprint — JiraFlow

**Timestamp:** 2026-02-12 03:15 EST  
**Project:** JiraFlow  
**Focus:** API hardening / input validation

## What I shipped
Hardened triage endpoint request validation to prevent low-quality or malformed inputs from reaching the triage engine.

### Changes
- Updated `TriageRequest` in `src/jiraflow/api/routes/triage.py`:
  - Added length constraints:
    - `ticket_id` (1-100)
    - `project_key` (1-20)
    - `title` (1-500)
    - `description` (1-20,000)
  - Added `field_validator` to reject whitespace-only values for required string fields.
- Updated `BatchTriageRequest`:
  - Enforced `tickets` list length `1-100` (reject empty batch calls).
- Added tests in `tests/api/test_triage.py`:
  - `test_analyze_rejects_blank_title`
  - `test_batch_analyze_rejects_empty_payload`

## Test run
```bash
uv run pytest tests/api/test_triage.py -q
```
Result: **16 passed**.

## Commit
- **Hash:** `c95d404`
- **Message:** `Harden triage input validation for blank fields and empty batches`

## Impact
- Reduces noisy/bad triage requests and avoids wasted usage on empty/garbage payloads.
- Improves reliability and data quality for triage scoring paths tied to ticket automation.
