# Directive 4: Forced Human Calibration Gate

**Status:** PENDING
**Goal:** Prevent scale hallucinations.

## Directives for Coding Agent

1.  **System Override:** Do not rely on PDF metadata for scale extraction.
2.  **UI Intercept:** Before ANY AI measurement, force the user to interact with a calibration widget.
    *   **Prompt:** "Scale Lock Required: Please click two points on a known dimension."
    *   **User Action:** User clicks the ends of a known object (e.g., a parking stall) and inputs the dimension (e.g., "18 feet").
    *   **Backend:** Calculate the exact pixel distance between the two clicks.
    *   **Persistence:** Store this `pixels_per_foot` ratio in the `project_settings` table.
3.  **Math Engine:** The deterministic math engine must use this manually verified ratio for all subsequent calculations on that sheet.
