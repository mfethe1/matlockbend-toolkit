# Directive 5: Cognitive Friction & Synthetic Audits

**Status:** PENDING
**Goal:** Prevent "Alert Fatigue" and lazy approvals.

## Directives for Coding Agent

1.  **UI:** Disable any "Select All -> Approve" functionality for high-value items.
2.  **Approvals:** Force the user to manually type their initials next to the AI's calculation before the "Export Bid" button unlocks for the top 3 most expensive line items in any bid.
3.  **Synthetic Audit:** Randomly (e.g., 1 out of every 40 line items), the system must intentionally blank out a value or flag a mathematically correct item as "Low Confidence", forcing the human to actually open the blueprint and type in a number.
    *   **Logic:** Track 'Time to Approve' on the frontend.
    *   **Action:** If a user clicks approve on a line item worth over $50,000 in under 3 seconds, intercept the click, block the approval, and render a modal stating: "Security Audit: Please manually verify the linear footage on plan sheet C-4 before proceeding."
