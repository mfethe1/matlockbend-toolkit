# BuildBid Research: PDF Site Plan → 2D Polygon Layout → 3D Pipeline

**Date:** 2026-02-23/24  
**Scope:** Subdivision site plans (80+ lots, roads, stormwater, utilities), bid-focused workflow.  
**Goal:** Recommend a production-ready architecture that balances extraction accuracy, UX speed, and visual impact.

---

## Executive Summary (What to build first)

1. **Do not start with AI image generation.** Start with a deterministic **vector extraction + topology cleanup** pipeline from PDF.
2. Build a **2D canonical geometry layer** (Lot, Road, Utility polylines/polygons) as system-of-record.
3. Use **hybrid extraction**:
   - Primary: `PyMuPDF` (`get_drawings`) for vector paths
   - Secondary: `pdf.js` operator-level parsing for hard PDFs
   - Fallback: raster+vision (Claude/Gemini style structured polygons)
4. Ship **React + SVG** first for map overview and click-to-lot estimate drill-down.
5. Add **Three.js (R3F)** for interactive editing only after 2D data model is stable.
6. Treat AI 3D image models (Gemini/DALL·E/Flux/etc.) as **static marketing overlays**, not geometry truth.

---

## 1) PDF lot/plot polygon extraction

## 1.1 Problem reality in subdivision plans
Typical civil plan sets include:
- vector linework + hatches + text + symbols,
- inconsistent layer naming,
- disconnected segments at curb/parcel boundaries,
- duplicate overlays (revisions, viewport artifacts),
- non-georeferenced sheets or local engineering coordinates.

Your extraction pipeline must therefore solve **geometry reconstruction**, not just “read shapes.”

## 1.2 Tool capability comparison

### PyMuPDF (recommended primary extractor)
- Strong access to vector drawings (`Page.get_drawings()`), including path commands and styling metadata.
- Practical for Python-first backend geometry processing.
- Useful helper patterns exist for grouping/cluster drawings (community/docs discuss `cluster_drawings`).

**Best use:** First-pass vector collection + path normalization + geometry graph building.

### pdf.js / pdfjs-dist (recommended JS fallback + browser-side inspect)
- Excellent for low-level PDF content stream/operator handling.
- Can recover path/text placement where higher-level libs flatten too aggressively.

**Best use:** If a plan fails in PyMuPDF, re-run with operator-level parser to recover lost primitives.

### pdf-lib
- Great for PDF creation/modification, drawing paths, annotations.
- **Not ideal as a primary extraction engine** for complex civil vector reconstruction.

**Best use:** writing QC overlays back into PDFs (e.g., extracted lot IDs in red for reviewer validation).

### Tabula
- Table extractor; official docs emphasize text-based table use.
- Not suitable for parcel/road polygon extraction.

**Best use:** pull tabular legends/schedules (lot areas, utility counts) to reconcile with geometry.

### Vision-based structured polygon extraction (Claude/Gemini-like)
- Useful when vector source is rasterized/scanned or semantically ambiguous.
- Can infer lot boundaries from visual cues even when CAD layering is poor.
- Risk: hallucinated boundaries, inconsistent vertex precision.

**Best use:** targeted fallback and QA assistant, not source-of-truth for quantity takeoff.

### DeepFloorplan
- Strong for building floorplan segmentation research; domain is interior layouts.
- Limited direct fit for large civil subdivision site plans (roads/utilities/parcel legal boundaries).

**Best use:** inspiration for segmentation architecture, not direct production model for civil plats.

## 1.3 Recommended extraction architecture

```mermaid
flowchart LR
  A[PDF Upload] --> B[Vector Extract: PyMuPDF]
  B --> C[Path Normalize]
  C --> D[Topology Build]
  D --> E[Polygonize Lots/Roads]
  E --> F[Semantic Labeling Rules + OCR]
  F --> G[QC Scoring]
  G -->|low confidence| H[Fallback: pdf.js operators]
  G -->|very low confidence| I[Raster + Vision polygon assist]
  H --> C
  I --> F
  G --> J[Canonical GeoJSON + metadata]
```

## 1.4 Geometry reconstruction details (critical)

1. **Normalize coordinates**
   - unify PDF coordinate system (y-axis inversion handling),
   - flatten transforms to absolute coordinates,
   - convert units once (ft/m).

2. **Snap + simplify**
   - snap tolerance (e.g., 2–8 px equivalent at drawing scale),
   - deduplicate near-collinear segments,
   - split intersections into graph nodes.

3. **Polygonization**
   - build planar graph,
   - find closed rings,
   - classify ring types (outer lot, road median, pond, easement).

4. **Semantic assignment**
   - OCR/parsed text anchors (LOT 12, BLOCK A),
   - nearest-neighbor to ring centroid,
   - roadway class from line style/width and labels.

5. **Confidence score per object**
   - closure confidence,
   - label confidence,
   - overlap/invalid geometry checks.

## 1.5 Data schema (canonical)

```ts
type SiteFeature = {
  id: string;
  kind: 'lot' | 'road' | 'utility' | 'stormwater' | 'easement';
  polygon?: number[][][];     // GeoJSON-like ring arrays
  polyline?: number[][];      // for utilities/centerlines
  areaSqFt?: number;
  lengthFt?: number;
  sourcePage: number;
  sourceConfidence: number;   // 0..1
  labels: { text: string; confidence: number }[];
  attrs: Record<string, string | number | boolean>;
};
```

---

## 2) 2D map with real spatial layout (not grid)

## 2.1 Rendering choices

### React + SVG (recommended phase 1)
- Best for crisp vector parcels + labeling + hit-testing + easy CSS states.
- Very good for 80–300 lot interactions if virtualized and memoized.

### react-konva / Canvas
- Better when feature count explodes (>10k objects) or heavy panning at 60fps.
- Harder text/edit semantics than SVG.

### D3.js
- Use for scales, zoom/pan transforms, geometry helpers; avoid over-coupling full D3 DOM lifecycle with React.

### Leaflet/MapLibre
- Use only when georeferenced or when blending with basemaps/GIS tiles.
- For local-coordinate plans, a pure SVG viewport is simpler and faster.

## 2.2 UX pattern for bidding workflow
- **Overview:** full site colored by bid status (not started/in progress/finalized).
- **Click lot:** opens right-side estimate panel.
- **Batch operations:** multi-select contiguous lots, apply house envelope template.
- **Filter overlays:** grading, utilities, stormwater, road phases.

## 2.3 React/SVG skeleton

```tsx
<svg viewBox={`${minX} ${minY} ${w} ${h}`}>
  {lots.map(lot => (
    <path
      key={lot.id}
      d={toSvgPath(lot.polygon)}
      className={lot.id === selectedLot ? 'lot selected' : 'lot'}
      onClick={() => setSelectedLot(lot.id)}
    />
  ))}
</svg>
```

---

## 3) Gemini 3.1 Pro ("Nano Banana") for 3D overlays

## 3.1 Can it generate realistic 3D renderings from 2D site plans?
**Short answer:** yes for compelling static visuals, no for engineering-accurate geometry guarantees.

Google’s current Gemini image docs/marketing indicate native image generation/editing flows. That is useful for “aerial 3D look” outputs from plan context. But for takeoff-grade workflows:
- exact parcel boundaries,
- true dimensions,
- utility elevation constraints,
are not reliably preserved by text-to-image models.

## 3.2 Practical prompting pattern
Use **image-to-image with structure lock language**:
- Input: cleaned 2D site map render + legend mask.
- Prompt: “Create photorealistic oblique aerial render preserving parcel boundaries and road centerlines exactly; no new lots; maintain lot labels.”
- Negative prompts: “no extra buildings, no altered road topology, no fantasy terrain.”

## 3.3 Quality expectations
- Good: lighting, landscaping realism, stakeholder wow-factor.
- Weak: geometric fidelity, repeatability, deterministic revisions.

## 3.4 Comparison for static render generation

- **Gemini image generation**: strong multimodal iteration workflow; good for conversational refinement.
- **DALL·E 3**: strong prompt adherence and clean composition; API ecosystem mature (watch deprecation/migration notes in OpenAI docs).
- **Midjourney**: excellent aesthetics, but no broadly available official public API (mostly unofficial wrappers).
- **SDXL / Flux via fal.ai**: strong control and cost/perf flexibility; best for programmatic batch rendering pipelines.

## 3.5 Recommendation
Adopt **dual provider** strategy:
1. Gemini for interactive creative iteration,
2. Flux (fal.ai) or SDXL for deterministic API production jobs.

---

## 4) Interactive 3D model editing (Three.js / React Three Fiber)

## 4.1 Core interaction stack
- **Selection:** raycasting from pointer into lot meshes.
- **Editing:** `TransformControls` (translate/scale/rotate with constraints).
- **State:** central store (Zustand/Redux) for geometry + estimate params.
- **Undo/Redo:** command stack (immutable diffs or patch history).

## 4.2 Recommended scene model
- Lot base meshes extruded from 2D polygons.
- Separate layers for roads/utilities (toggle visibility).
- House envelopes as parametric assets snapped to lot constraints.

## 4.3 Editing loop
1. User selects lot mesh.
2. User applies envelope preset (A/B/C).
3. User drags setbacks/footprint extents.
4. Cost engine recomputes in real-time.
5. Change committed as command for undo/redo.

## 4.4 Example command pattern

```ts
interface Command {
  do(): void;
  undo(): void;
  label: string;
}

class ResizeEnvelopeCommand implements Command {
  constructor(private lotId: string, private prev: Envelope, private next: Envelope) {}
  do() { store.setEnvelope(this.lotId, this.next); }
  undo() { store.setEnvelope(this.lotId, this.prev); }
  label = 'Resize envelope';
}
```

---

## 5) Hybrid approach architecture (2D + AI 3D render + editable 3D)

## 5.1 Component roles
- **2D SVG map (truth + speed):** navigation, lot selection, status overlays.
- **AI 3D render (wow):** proposal storytelling, client-facing exports.
- **Interactive 3D scene (edit):** what-if modeling and envelope/cost tuning.

## 5.2 Shared state contract
Use one shared project model:
- canonical geometry (GeoJSON-like),
- estimate params,
- render assets references,
- revision history.

All views read/write through same state layer.

## 5.3 View-switching pattern
- `Map2D` tab default.
- `Render3D` tab for generated stills (non-editable).
- `Edit3D` tab for geometry edits.
- Persist selection context between tabs (`selectedLotId`, camera bookmarks).

## 5.4 Suggested service boundaries
- **Extraction service:** PDF→geometry.
- **Estimation service:** quantities + cost rules.
- **Render service:** AI image jobs.
- **Viewer API:** signed URLs + cached tiles/renders.

---

## 6) Competitive analysis (ProEst, PlanSwift, Togal.ai, ConstructConnect, Bluebeam)

## Observed positioning

### ProEst (Autodesk ecosystem)
- Strong digital takeoff and estimating integration.
- Emphasis appears stronger on 2D takeoff + cost workflows than immersive 3D parcel editing.

### PlanSwift
- Mature click-takeoff workflow on 2D plans.
- Market perception frequently frames it as classic 2D estimating tool with limited native 3D workflow.

### Togal.ai
- AI-assisted plan detection/search/counting is core differentiator.
- Fast quantity workflows from plans; still largely takeoff-centric vs interactive 3D scene editing.

### ConstructConnect
- Strong project intelligence + takeoff products and trade-specific tools.
- Some products mention 3D/automated takeoff, but end-to-end “editable lot digital twin for bidding” is not dominant narrative.

### Bluebeam
- Supports creating/embedding/interacting with 3D PDF content (U3D/IFC workflows).
- Strong review/markup interoperability; less focused on AI-native parcel extraction + bid simulation loop.

## Competitive gap BuildBid can own
1. **Subdivision-native lot intelligence** (not generic room takeoff).
2. **2D truth ↔ 3D edit synchronization** with live bid impacts.
3. **Fast visual storytelling** via AI aerial renders tied to exact lot IDs.
4. **Confidence-scored extraction** + human-in-the-loop correction UI.

---

## Priority-ordered implementation plan

## Phase 0 (1–2 weeks): foundation
- Define canonical geometry + estimate schema.
- Build upload, job queue, and project revision model.
- Add QC artifact generation (overlay PDF/SVG for reviewer approval).

## Phase 1 (2–4 weeks): deterministic extraction MVP
- Implement PyMuPDF vector extraction and polygonization.
- Add OCR-based lot label linking.
- Produce confidence scores and manual correction panel.

**Exit criteria:** 80+ lot plan processed with >90% lot boundary closure and editable corrections.

## Phase 2 (2–3 weeks): 2D production UI
- React + SVG site map with zoom/pan, selection, filtering.
- Lot drill-down estimate panel and batch updates.
- Export GeoJSON + CSV quantities.

## Phase 3 (3–5 weeks): 3D interactive editing
- R3F scene from 2D polygons.
- Envelope presets, transform controls, undo/redo.
- Live cost recalculation bindings.

## Phase 4 (1–2 weeks): AI render overlay
- Add Gemini/Flux rendering pipeline from normalized 2D snapshot.
- Human approval workflow and gallery versioning.
- Watermark as “Conceptual Visual” to avoid scope confusion.

## Phase 5: hardening
- Benchmark extraction confidence by drawing style/vendor.
- Add fallback parsers (pdf.js operator path) for failure cases.
- Instrument time-to-first-estimate, correction minutes per plan, bid conversion lift.

---

## Risks and mitigations

- **Risk:** low-quality scanned plans break vector pipeline.  
  **Mitigation:** raster vision fallback + manual trace UI.

- **Risk:** AI render diverges from legal parcel geometry.  
  **Mitigation:** strict separation of visual overlay vs estimating geometry.

- **Risk:** 3D editor complexity slows release.  
  **Mitigation:** ship 2D-first value, defer 3D editing to phase 3.

---

## Recommended stack (final)

- **Backend extraction:** Python (PyMuPDF + shapely/geopandas-like geometry ops)
- **Fallback parser:** Node `pdfjs-dist` worker for operator-level recoveries
- **2D frontend:** React + SVG (+ D3 zoom utilities)
- **3D frontend:** React Three Fiber + drei TransformControls
- **State:** Zustand/Redux + command history
- **AI rendering:** Gemini (iterative UX) + Flux/fal.ai (batch deterministic)
- **Storage:** canonical GeoJSON + revision snapshots + render assets

---

## Source notes (high-signal references used)
- PyMuPDF drawing/vector extraction docs and related guidance (`get_drawings`, drawing recipes).
- Tabula repo docs emphasizing text-table extraction and text-based PDF caveat.
- Bluebeam technical docs for 3D PDF creation/embedding/editing.
- Google Gemini image generation documentation/search snippets (image generation/editing positioning).
- fal.ai Flux API listings (text-to-image programmable endpoints).
- Vendor pages for ProEst/PlanSwift/Togal.ai/ConstructConnect positioning.

> Note: Some vendor claims come from marketing pages and should be validated in product trials before procurement decisions.
