# Directive 6: The Defensive NLP Hunter (NIC/RFI)

**Status:** PENDING
**Goal:** Avoid bidding on work "Not In Contract".

## Directives for Coding Agent

1.  **Hunter Agent:** Create a dedicated LLM sub-agent.
    *   **Prompt:** "Scan all blueprint notes and spec manuals for the terms: 'NIC', 'Not in Contract', 'By Others', 'Future Phase', or 'GC to Provide'."
    *   **Detection:** If an object or measurement is spatially near these words, or semantically linked to them, flag it with a RED bounding box and automatically zero-out its cost in the estimate matrix.
2.  **RFI Generator:**
    *   **Trigger:** When the Conflict Watchdog (Directive 2) or Hunter Agent (Directive 6) flags an issue.
    *   **Action:** Pass the context to the LLM.
    *   **Output:** Generate a professional RFI email draft addressed to the architect, asking for clarification.
    *   **UI:** Display this draft in the 'Project Warnings' widget.
