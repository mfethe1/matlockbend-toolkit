# 3D Vision for Construction — Research & Demo Plan

## Available Open-Source Models (What Actually Works Today)

### Tier 1: Ready for Demo Next Week

| Model | What It Does | Speed | Demo Feasibility |
|-------|-------------|-------|-----------------|
| **SAM 3D Objects** (Meta) | Single photo → 3D Gaussian splat of any object | ~10-30s/object | ✅ Can demo on construction components |
| **TripoSR** (Stability AI) | Single photo → 3D mesh (GLB/OBJ) in <0.5s | <1 second | ✅ Best for quick demo — very fast |
| **DUSt3R/MASt3R** (Naver) | Multi-photo → full 3D scene reconstruction | 30-60s | ✅ Good for site walkthroughs |
| **SAM 3** (Meta) | Segment anything in images — identify every component | <1s | ✅ Foundation for the pipeline |
| **Depth Anything V2** | Single photo → depth map | <1s | ✅ Enables measurement from photos |

### Tier 2: Needs Integration Work (2-4 weeks)

| Model | What It Does | Construction Use Case |
|-------|-------------|----------------------|
| **Meshroom/AliceVision** | Multi-photo photogrammetry → point cloud → mesh | Full site reconstruction from drone/phone photos |
| **Gaussian Splatting (3DGS)** | Photo set → navigable 3D scene | Virtual site walkthrough from photos |
| **Plan2Scene** | Floor plan → 3D textured mesh | Blueprint to 3D visualization |
| **Floor Plan AI** (commercial) | 2D plan → 3D render | Competitor — we can build this |

### Tier 3: Research Stage (1-3 months)

| Approach | What It Could Do |
|----------|-----------------|
| Fine-tuned SAM 3 for construction | Identify pipes, conduit, framing, fixtures automatically |
| TripoSR + Claude Vision pipeline | Photo → identify components → 3D model each → assemble scene |
| Gaussian splat + measurement | Navigable 3D model with accurate dimensions |

## The Construction-Specific Pipeline

### Use Case 1: "Photo → 3D Model → Estimate" (The Killer Demo)

```
Contractor takes phone photos of job site
        ↓
SAM 3 segments every construction component
(pipes, framing, walls, fixtures, damage areas)
        ↓
Depth Anything V2 estimates distances + dimensions
        ↓
TripoSR/SAM 3D generates 3D mesh per component
        ↓
Claude Vision identifies each component + quantities
        ↓
BuildBid estimate engine prices everything
        ↓
User sees: 3D model + line-item estimate + editable grid
```

**Why this is game-changing**: Every existing estimating tool requires the contractor to manually measure plans. We'd be the first to go from *photos* to *priced 3D model* automatically.

### Use Case 2: "Talk to Build a Plan" (Voice → 3D)

```
Contractor says: "I need a 2,400 sq ft ranch with 3 bed 2 bath,
                  attached 2-car garage, open kitchen concept"
        ↓
Claude generates structured room layout (JSON)
        ↓
Procedural 3D generator builds floor plan + walls
        ↓
Three.js renders interactive 3D model in browser
        ↓
BuildBid prices the entire structure from the model
        ↓
User can modify in 3D ("make the kitchen bigger")
→ Estimate updates in real time
```

### Use Case 3: "Drone → Site Model → Progress Tracking"

```
Drone flies over construction site (or phone video walkthrough)
        ↓
DUSt3R/MASt3R reconstructs full 3D scene from frames
        ↓
Compare against the original plan/model
        ↓
AI identifies: what's built, what's remaining, what's wrong
        ↓
Auto-generate: progress report + remaining cost estimate
```

## What We Can Demo Next Week (Realistic)

### Demo 1: Photo → Segmented Components → Estimate (2-3 days to build)
- Use SAM 3 to segment a construction photo (job site, blueprint, damage)
- Claude Vision labels each segment (pipe, wall, fixture, etc.)
- BuildBid prices each identified component
- Display: original photo with highlighted segments + price overlay
- **Tech**: SAM 3 API or local model + existing BuildBid extraction pipeline

### Demo 2: 3D Model Viewer for Estimates (1-2 days to build)
- We already have Three.js in the app (ModelViewer component exists)
- Generate a 3D model from a floor plan using TripoSR (API call)
- Display alongside the estimate with clickable rooms/areas
- Click a room → see that room's line items
- **Tech**: Tripo3D API ($0.10/model) or TripoSR local + Three.js

### Demo 3: Blueprint → Interactive 3D Walkthrough (3-4 days)
- Upload a floor plan PDF
- Claude extracts room layout + dimensions (we already do this)
- Procedurally generate 3D walls/rooms from the extracted data
- Render in Three.js with orbit controls
- Overlay cost heat map (red = expensive areas, green = standard)
- **Tech**: Custom Three.js scene generator from our existing room extraction

## Technical Architecture for 3D Features

```
┌──────────────────────────────────────┐
│         BROWSER (Three.js)           │
│  - 3D model viewer (GLB/OBJ/PLY)    │
│  - Interactive measurement tools     │
│  - Cost overlay / heat map           │
│  - Room click → line items           │
└──────────────┬───────────────────────┘
               │
┌──────────────▼───────────────────────┐
│      API ROUTES (Next.js)            │
│  /api/3d/segment    → SAM 3         │
│  /api/3d/depth      → Depth Anything │
│  /api/3d/reconstruct → TripoSR/DUSt3R│
│  /api/3d/generate   → Procedural    │
└──────────────┬───────────────────────┘
               │
┌──────────────▼───────────────────────┐
│      ML WORKER (Python/GPU)          │
│  - SAM 3 inference                   │
│  - Depth Anything V2                 │
│  - TripoSR (local) or API           │
│  - DUSt3R/MASt3R for multi-photo    │
│  Deployment: Railway GPU, Modal, or  │
│  Replicate API for quick start       │
└──────────────────────────────────────┘
```

## GPU/Compute Options for ML Models

| Option | Cost | Speed | Best For |
|--------|------|-------|----------|
| **Replicate API** | $0.001-0.05/run | Fast | Quick demo, no GPU setup |
| **Tripo3D API** | $0.10/model | Very fast | Image→3D specifically |
| **Modal** | $0.80/hr GPU | On-demand | Custom models (SAM 3, DUSt3R) |
| **Railway GPU** | ~$1/hr A10G | Persistent | Production workloads |
| **fal.ai** | Pay per call | Fast | TripoSR + SAM hosted |

## Recommended Demo Path for Next Week

**Day 1-2**: Demo 2 — 3D Model Viewer
- Hook up Tripo3D or fal.ai API for image→3D
- Display in existing Three.js viewer
- Cheapest, fastest path to "wow" demo

**Day 2-3**: Demo 3 — Blueprint → 3D Walkthrough
- Use existing room extraction data
- Procedurally generate Three.js scene from rooms
- Add cost heat map overlay

**Day 3-5**: Demo 1 — Photo Segmentation + Pricing
- Integrate SAM 3 via Replicate API
- Overlay segment labels + costs on the original photo
- This is the money shot for investors/customers

## Competitive Moat This Creates

No estimating tool does this:
1. **PlanSwift**: Manual point-and-click measurement on PDFs
2. **Bluebeam**: Manual markup and measurement
3. **STACK**: Cloud takeoff but still manual
4. **Procore**: Zero 3D capability in preconstruction

If we can go from **phone photo → 3D model → priced estimate** in under 60 seconds, we're not competing with these tools anymore. We're replacing the entire workflow.
