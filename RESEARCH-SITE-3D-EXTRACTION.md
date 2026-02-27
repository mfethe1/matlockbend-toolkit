# RESEARCH: Construction Site Plan 3D Extraction (SAM3D Theory)

## Problem Statement
Traditional 3D site models are either:
1.  **Generic**: Cubes based on area (current BuildBid implementation).
2.  **Manual**: Hand-drawn by BIM engineers in Revit (too slow/expensive).

**Goal**: Automate the extraction of exact parcel geometries (polygons) from construction PDF/Image plans and generate an interactive, granular 3D model.

---

## Technical Solution: The "Build Theory"

### 1. Spatial Parsing Layer
*   **Segment Anything Model (SAM)**: Use SAM-2 or similar to generate masks for every closed boundary in the site plan.
*   **Contour Analysis**: Convert masks to polygon vertex arrays (`[[x1, y1], [x2, y2], ...]`).
*   **Coordinate Normalization**: Use the plan's scale (e.g., 1" = 50') to convert pixel coordinates to absolute site coordinates.
*   **Entity Recognition**: Pass the plan to Gemini 2.0 / Claude 3.5 Sonnet to identify the Lot Numbers (Lot 1, Lot 2) associated with each polygon.

### 2. Entity Linking (The Data Bridge)
*   **Cost Engine Integration**: Match "Lot 1" from the spatial parser with "Lot 1" line items in the estimate.
*   **Granularity**: Each lot becomes a distinct object in the Three.js scene with its own metadata:
    *   `id`: Lot ID
    *   `vertices`: Polygon array
    *   `area`: Calculated from polygon
    *   `total_cost`: Sum of assigned line items
    *   `home_type`: (e.g., 3-bed ranch)

### 3. Progressive 3D Rendering
*   **Global View**: Extruded lot polygons. Heatmap coloring based on cost per sq ft.
*   **Dive-In View**: When a lot is clicked:
    *   Swap the generic flat polygon for a detailed 3D "House Envelope."
    *   Procedural generation of the house based on extracted floor area and height.
    *   Add site-specific civil details (driveway apron, service laterals).

### 4. Hybrid Visuals (Interactive + Static Overlay)
*   **Static Layer**: Use a Vision model to generate a "Marketing Render" based on the extracted layout.
*   **Interaction**: The marketing render is used as a background/underlay for the interactive 3D controls.
*   **AR Ready**: Because coordinates are real-world normalized, the model can be placed on the actual GPS location using ARKit/ARCore.

---

## Implementation Roadmap (Next 48 Hours)

1.  **Stage 1: Coordinate Extraction (POC)**
    *   Test extracting Lot 1-10 polygons from Georgia Site Plan using Claude Vision + OpenCV.
    *   Update `SceneDefinition` JSON schema to support `vertices`.

2.  **Stage 2: Three.js Polygon Renderer**
    *   Modify `site-3d-viewer.tsx` to use `THREE.Shape` and `THREE.ExtrudeGeometry`.
    *   Implement "Click to Focus" on individual lots.

3.  **Stage 3: Marketing Render Loop**
    *   Auto-generate prompt for Gemini 2.0 based on site plan layout: *"Photo-realistic aerial view of a subdivision with [X] lots, asphalt roads, green retention areas, based on this layout: [Polygon Data]"*.

---

## Research Logs
- **2026-02-23**: Initial theory drafted. Identified SAM-2 as the primary segmentation candidate. Validated that 1,300+ line items in Spring Lake are already lot-associated.
