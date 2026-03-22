# Directive 3: The Document_Diff Microservice (Addendums)

**Status:** PENDING
**Goal:** Handle mid-bid changes without losing work.

## Directives for Coding Agent

1.  **Version Control:** Create a `document_versions` table in Supabase (file_v1, file_v2).
2.  **Diff Engine:** Build a Python microservice triggered on document upload.
    *   **Text Diff:** Use `pdfplumber` to extract and compare text content.
    *   **Visual Diff:** Use `OpenCV` or `ImageMagick` to generate a visual overlay of the new blueprint on the old one. Highlight added geometry in **GREEN** and removed geometry in **RED**.
3.  **State Management:**
    *   Identify previously approved estimate line items that map to changed spatial areas.
    *   Automatically change their database status from `Approved` to `Needs Re-Verification`.
    *   Calculate and display a 'Delta Estimate' (e.g., '+$14,500 due to Addendum 2').
