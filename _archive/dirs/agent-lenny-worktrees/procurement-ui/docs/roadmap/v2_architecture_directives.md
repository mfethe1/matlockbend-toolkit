# BuildBid v2: Architecture & Edge Case Directives
**Target:** Enterprise-grade estimating platform with strict liability guardrails.
**Status:** DRAFT - Actionable Directives for Coding Agents

## Core Philosophy
1.  **Deterministic Math:** AI extracts data; Python does the math. No LLM calculations.
2.  **Liability Shield:** "Explainability Engine" links every number to a source pixel.
3.  **Conflict Watchdog:** Specs supersede drawings. We must detect mismatches.
4.  **Human-in-the-Loop (HITL):** Cognitive friction is a feature, not a bug.

---

## 🚀 Directive 1: The Deterministic Math Engine
**Goal:** Remove stochastic math risk.
**Implementation:**
-   **System Override:** Remove all calculation responsibilities from LLM prompts.
-   **Output:** LLM returns strictly typed JSON (e.g., `{"item": "sidewalk", "length_lf": 1000, "width_ft": 4, "thickness_inches": 6}`).
-   **Microservice:** Build a Python service that takes this JSON -> converts units -> calculates CY -> applies waste factor -> returns cost.
-   **Validation:** If a variable (e.g., thickness) is missing, throw `MissingDimensionError` and force UI input.

## 🚀 Directive 2: The Cross-Document RAG Watchdog
**Goal:** Detect "Spec vs. Blueprint" contradictions.
**Implementation:**
-   **Vector DB:** Use Supabase `pgvector`.
-   **Ingestion:** Parse PDF Spec Books -> Chunk by CSI Division (e.g., "Division 03 - Concrete").
-   **Watchdog Worker:** When AI extracts an item (e.g., "concrete"), query vector DB for relevant specs.
-   **Conflict Logic:** If Spec says "4000 PSI" and Drawing says "3000 PSI", trigger `project_warnings` and UI alert.

## 🚀 Directive 3: The Document_Diff Microservice (Addendums)
**Goal:** Handle mid-bid changes without losing work.
**Implementation:**
-   **Version Control:** Track `file_v1`, `file_v2` in Supabase.
-   **Diff Engine:** On new upload, run visual diff (OpenCV) + text diff (pdfplumber).
-   **UI:** Overlay new vs. old. Green = Added, Red = Removed.
-   **State:** Flag affected line items as "Needs Re-Verification". Calculate "Delta Estimate".

## 🚀 Directive 4: Forced Human Calibration Gate
**Goal:** Prevent scale hallucinations.
**Implementation:**
-   **No Auto-Scale:** Do not trust PDF metadata scale.
-   **UI Intercept:** Before ANY measurement, force user to click two points on a known dimension (e.g., a parking stall).
-   **Backend:** Store `pixels_per_foot` ratio for that specific sheet. Lock all math to this ratio.

## 🚀 Directive 5: Cognitive Friction & Synthetic Audits
**Goal:** Prevent "Alert Fatigue" and lazy approvals.
**Implementation:**
-   **Disable "Select All":** Remove bulk approval for high-value items.
-   **Initials Required:** Force manual initials for top 3 cost items.
-   **Synthetic Audit:** Randomly flag 1/40 valid items as "Low Confidence" to force manual review.
-   **Speed Trap:** If a user approves a >$50k item in <3 seconds, block it and require re-review.

## 🚀 Directive 6: The Defensive NLP Hunter (NIC/RFI)
**Goal:** Avoid bidding on work "Not In Contract".
**Implementation:**
-   **Hunter Agent:** Scan for "NIC", "By Others", "Future Phase".
-   **Action:** If found near a measurement -> Zero out cost + Red Bounding Box.
-   **RFI Gen:** Auto-draft an RFI email to the architect for any detected ambiguity.

---

## 🎯 Immediate Monday Demo Plan
**Objective:** Prove safety/liability awareness, not just speed.
1.  **Environment:** Local Railway/Supabase setup.
2.  **Data:** 3 Dummy Bids (Eckert's math).
3.  **The "Hero" Moment:** Upload a document where Spec (4000 PSI) contradicts Drawing (3000 PSI).
4.  **Result:** Show the app triggering a RED warning and drafting an RFI.
