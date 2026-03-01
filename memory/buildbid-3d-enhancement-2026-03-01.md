# BB-PM-7: 10X 3D Rendering Enhancement — Evidence

**Date:** 2026-03-01  
**Task:** Build a 10X 3D Rendering & Dynamic Visualization Pipeline  
**Commit:** `64c335f`  
**Branch:** main

---

## What Was Built

### New File: `src/lib/floorplan3d-utils.ts`
Pure, testable utility functions extracted for:
- `getRoomType(name)` — room type classifier
- `getPBRMaterial(name)` → `PBRMaterialConfig` — PBR roughness/metalness/opacity per room type
- `calcCostDensity(cost, area)` — cost per sqft
- `heatmapColor(normalized)` — blue→green→yellow→red gradient as hex
- `normalizeHeatmap(densities[])` — min-max normalize to [0,1]
- `exportCanvasToPNG(canvas)` — async WebGL canvas → PNG Blob
- `downloadBlob(blob, filename)` — trigger browser download
- `cameraIntroProgress(elapsedMs, durationMs)` — ease-out cubic for camera intro

### Enhanced: `src/components/FloorPlan3D.tsx`
**a. Dynamic geometry:**
- Windows rendered as glass-effect panels (low roughness, 35% opacity, with edge frames)
- Doors rendered as wood-textured slabs with frames
- Sloped roofs for bedroom/living/kitchen/entry via THREE.Line primitives

**b. PBR Materials + Lighting:**
- Per-room-type roughness/metalness (bathroom: tile=0.2, garage: concrete=0.9, bedroom: wood=0.65)
- `<Environment preset="city" />` for realistic IBL reflections
- Enhanced directional light with proper shadow camera bounds
- Hemisphere light with sky-blue + warm-earth tones

**c. Animated Camera Intro:**
- 3-second ease-out cubic fly-in from far-orbit to close-orbit on scene mount
- `CameraIntro` component with `useFrame` + delta accumulation

**d. Cost Heatmap Overlay:**
- Toggle button (shows only when rooms have `cost` data)
- Blue→red gradient by cost/sqft density
- `HeatmapLegend` showing min/max $/sqft range
- Replaces room type legend when active

**e. Export to PNG:**
- `preserveDrawingBuffer: true` on WebGL canvas
- ⬇️ Export PNG button → downloads timestamped PNG
- Uses `glRef` passed through Scene to capture the renderer

---

## Test Results

```
Test Files  28 passed | 3 skipped (31)
     Tests  338 passed | 31 skipped (369)
  Duration  2.10s
```

**New tests added:** `tests/floorplan3d-enhanced.test.ts` — 31 tests  
All 290 pre-existing tests remain green (now 338 total passing).

### Test coverage for BB-PM-7:
- ✅ PBR material assignment per room type (7 tests)
- ✅ Heatmap color calculation (5 tests)
- ✅ Heatmap normalization (5 tests)
- ✅ Cost density calculation (4 tests)
- ✅ Export function exists + returns Blob (4 tests)
- ✅ Camera intro animation progress (4 tests)
- ✅ Integration: full heatmap pipeline (2 tests)

---

## Build
Production build passed TypeScript checks and compiled successfully.

---

## DID / NEXT / NEED
- **DID:** Full 5-feature 3D enhancement pipeline implemented and tested
- **NEXT:** Integrate `cost` field into room data from estimate parser so heatmap auto-populates
- **NEED:** Nothing — this ticket is complete
