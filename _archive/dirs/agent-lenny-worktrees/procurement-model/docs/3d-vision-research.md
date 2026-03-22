# 3D Vision & CAD Generation Research for BuildBid
## Research Date: 2026-02-21

### Executive Summary

The open-source 3D/AI landscape has matured dramatically. We can realistically build a pipeline that takes construction photos or verbal descriptions and produces 3D models, floor plans, and CAD files. Here's what's available, what's demoable next week, and what the integration path looks like.

---

## Available Open Source Models

### Tier 1: Ready to Demo Next Week ⚡

#### 1. Meta SAM 3D Objects (Nov 2025)
- **What:** Single image → full 3D mesh with geometry, texture, and layout
- **Repo:** `github.com/facebookresearch/sam-3d-objects`
- **License:** Apache 2.0 (open source, commercial OK)
- **How it works:** Upload a photo → SAM 2 segments objects → SAM 3D reconstructs each object in 3D with Gaussian splatting
- **Output:** `.ply` (Gaussian splat), convertible to `.obj`/`.glb`
- **GPU needed:** Yes (inference requires ~8GB VRAM, A10G or better)
- **Demo potential:** HIGH. Contractor takes photo of a job site → we reconstruct it in 3D. "Here's your site in 3D from one iPhone photo."
- **Integration:** Python backend, runs on E2B/Modal/Replicate for serverless GPU

#### 2. DeepFloorplan + U-Net Floor Plan Segmentation
- **What:** Floor plan image → semantic segmentation (walls, doors, windows, rooms)
- **Repos:** `github.com/zlzeng/DeepFloorplan`, `github.com/ozturkoktay/floor-plan-room-segmentation`
- **Output:** Segmented floor plan with labeled rooms, wall vectors
- **GPU needed:** Minimal (runs on CPU)
- **Demo potential:** HIGH. Upload blueprint PDF → we detect all rooms, walls, doors → extract measurements → generate estimate
- **Integration:** Python, TensorFlow/PyTorch, easy to containerize

#### 3. Zoo.dev Text-to-CAD (KittyCAD)
- **What:** Text prompt → parametric CAD model
- **API:** Free API at `zoo.dev/text-to-cad`
- **Output:** STEP, STL, OBJ, glTF formats
- **Demo potential:** MEDIUM-HIGH. "Generate a 48-inch precast manhole with 8-inch inlet and outlet" → actual CAD model
- **Integration:** REST API, no GPU needed, free tier available

#### 4. Three.js + IFC.js for Web 3D Viewing
- **What:** Render 3D models and BIM/IFC files directly in the browser
- **Repos:** `github.com/IFCjs/web-ifc-three`
- **Demo potential:** HIGH. Embed 3D viewer directly in BuildBid's estimate page
- **Integration:** npm package, works with our Next.js stack

### Tier 2: Integrate This Month 🔧

#### 5. Text2BIM (TU Munich, open source)
- **What:** Multi-agent LLM framework that generates BIM models from text descriptions
- **Repo:** `github.com/dcy0577/Text2BIM`
- **Paper:** Published in Journal of Computing in Civil Engineering (March 2026!)
- **How:** LLM agents collaborate to convert "3-bedroom house with attached garage" → IFC/BIM model with internal layouts
- **Output:** BIM models with semantic information (walls, floors, rooms labeled)
- **Demo potential:** VERY HIGH for residential. "Describe your project" → full BIM model
- **Integration:** Python, needs Vectorworks or IfcOpenShell for IFC generation

#### 6. Nerfstudio / Gaussian Splatting
- **What:** Multiple photos → photorealistic 3D scene reconstruction
- **Repo:** `github.com/nerfstudio-project/nerfstudio`
- **Use case:** Contractor walks a job site recording video → we reconstruct the entire site in 3D
- **Output:** Point clouds, meshes, Gaussian splats (viewable in browser)
- **GPU needed:** Yes (training takes 5-30 minutes per scene)
- **Demo potential:** MEDIUM. Needs multiple photos. But the result is stunning.

#### 7. Point-SAM (ICLR 2025)
- **What:** 3D point cloud segmentation with prompts
- **Use case:** After 3D reconstruction, segment individual elements (pipes, manholes, trenches)
- **Demo potential:** MEDIUM. Chain: photos → 3D reconstruction → Point-SAM segments → labeled 3D model

### Tier 3: Research / Future 🔬

#### 8. Text2CAD (NeurIPS 2024 Spotlight)
- **What:** First AI framework for parametric CAD from multi-level text
- **Status:** Research code, not production-ready
- **Future:** Could enable "describe the fitting and get a CAD model"

#### 9. FloorPlanCAD Dataset (Hugging Face)
- **What:** Large dataset for training floor plan → CAD models
- **Use:** Fine-tune our own construction-specific model

---

## Recommended Demo Pipeline for Next Week

### Demo 1: "Photo to 3D Site Model" (Wow Factor)
```
Contractor's iPhone Photo → SAM 2 (segment objects) → SAM 3D Objects (reconstruct)
→ Three.js viewer in BuildBid → interactive 3D site model
```
- **Time to build:** 2-3 days (Python backend + Three.js viewer)
- **GPU:** Use Replicate/Modal for serverless inference ($0.01-0.05/image)
- **Impact:** "Take a photo, get a 3D model" — no one in construction has this

### Demo 2: "Blueprint to 3D Floor Plan" (Practical Value)
```
Blueprint PDF → DeepFloorplan (segment walls/rooms) → Extrude walls to 3D
→ Three.js viewer with measurements → auto-generate estimate from room data
```
- **Time to build:** 2-3 days (Python segmentation + wall extrusion)
- **No GPU needed** (runs on CPU)
- **Impact:** Automates the "stare at blueprint and measure" step

### Demo 3: "Talk to Build" (Agent Integration)
```
User: "I need a 2,400 sq ft ranch with 3 bedrooms, 2 baths, attached 2-car garage"
→ Agent calls Text2CAD API → generates 3D model → viewer renders it
→ Agent estimates cost based on generated geometry
```
- **Time to build:** 1-2 days (agent tool + Zoo.dev API + viewer)
- **Impact:** Natural language → visual + estimate. Closes the loop.

---

## Architecture for Integration

```
BuildBid Web App (Next.js)
├── /api/vision/segment     → SAM 2 segmentation (serverless GPU)
├── /api/vision/reconstruct → SAM 3D Objects (serverless GPU)
├── /api/vision/floorplan   → DeepFloorplan (CPU container)
├── /api/cad/generate       → Zoo.dev Text-to-CAD API
├── /api/cad/export         → DXF/IFC export (ezdxf Python library)
└── Components:
    ├── <ThreeDViewer />    → Three.js / React Three Fiber
    ├── <FloorPlanEditor /> → Interactive 2D editor
    └── <CADPreview />      → In-browser CAD preview
```

### GPU Options for Inference
| Provider | Cost | Latency | Best For |
|----------|------|---------|----------|
| **Replicate** | $0.01-0.10/run | 5-30s | SAM 3D, one-off inference |
| **Modal** | Pay per second GPU | 2-10s (warm) | High volume, custom models |
| **E2B** | Sandboxed execution | 10-30s | Safety-critical, multi-step |
| **Self-hosted A10G** | $0.60/hr | 1-5s | Production, low latency |

---

## Competitive Moat Analysis

**What Procore/PlanGrid/Bluebeam CANNOT do:**
- Photo → 3D model (they have zero vision AI)
- Text description → CAD file (they require manual CAD work)
- Auto-segmented blueprints with room detection
- Estimate generated from 3D geometry (they separate these workflows)

**What we'd be first to do in construction software:**
1. Single-photo 3D site reconstruction
2. Blueprint-to-3D with automatic measurement extraction
3. Voice/text description → 3D plan → estimate (end-to-end)
4. AI agent that understands the 3D context of the project

This is not incremental improvement. This is a category change.

---

## DXF/CAD Export Path

For generating actual CAD files contractors can open in AutoCAD/Revit:
- **ezdxf** (Python): Write DXF files programmatically. Mature, well-documented.
- **IfcOpenShell** (Python): Write IFC/BIM files. Open standard.
- **Pipeline:** LLM generates intermediate JSON (walls, rooms, dimensions) → deterministic converter → DXF/IFC file
- This is more reliable than having the LLM write raw CAD format directly.

---

## Risk Assessment

| Risk | Mitigation |
|------|-----------|
| SAM 3D quality on construction sites | Test with real job site photos early; fall back to multi-photo Gaussian splatting |
| GPU costs at scale | Start with serverless (Replicate); move to reserved GPU when volume justifies |
| CAD accuracy from AI | Always mark as "draft" — HITL verification before bid submission |
| Construction-specific training data | Use FloorPlanCAD dataset; collect real contractor blueprints over time |
| Model licensing | All listed models are Apache 2.0 or MIT — commercial use OK |
