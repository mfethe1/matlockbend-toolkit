---
name: estimate-consistency-reviewer
description: Review and harden construction estimates for consistency, plausibility, and safety before export. Use when validating bids, investigating quote drift, reproducing prior estimate deltas, blocking low-confidence outputs, and enforcing human-in-the-loop signoff.
---

Run this workflow for every outbound estimate:

1. Reconstruct inputs
- Collect all uploaded docs, extraction artifacts, and estimate JSON.
- Compare against last known successful bid snapshot.

2. Consistency checks
- Compute total $/SF and compare to reference-class range for region.
- Flag category mix anomalies (Concrete/HVAC/Electrical/Plumbing shares).
- Flag low-confidence (<0.85) and adjusted/zero-cost scope items.

3. Safety gates
- Block export if any critical findings remain.
- Require manual verification notes for all flagged items.

4. Explainability output
- Produce review summary with findings sorted by severity.
- Include recommended actions per finding.

5. Regression protection
- Save review result as part of estimate record.
- Re-run checks when docs/addenda are updated.

Use API route `POST /api/review-estimate` with `{ estimate, location }`.
