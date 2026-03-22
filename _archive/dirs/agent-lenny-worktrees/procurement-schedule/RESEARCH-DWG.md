# DWG & 3D Estimation Research Plan

## 1. DWG Ingestion & Parsing
**Challenge:** `.dwg` is a proprietary binary format. Node.js (Next.js) cannot parse it natively efficiently.
**Solution:**
- **Microservice:** Create a Python-based service using `ezdxf` (for DXF) or `LibreDWG` bindings.
- **Conversion:** Use `ODA File Converter` (if licensed) or `LibreDWG` `dwg2dxf` to convert uploaded DWG -> DXF.
- **Pipeline:**
  1. User uploads `.dwg` to `buildbid.app/upload`.
  2. Server saves file to Supabase Storage.
  3. Server triggers Python worker (Railway/modal).
  4. Worker converts DWG -> DXF -> SVG/GeoJSON.
  5. Worker extracts layers (e.g., "A-WALL", "E-LITE").

## 2. 3D Modeling (SAM3D Integration)
**Goal:** "Segment Anything 3D" (SAM3D) for point clouds/meshes from 2D CAD?
- **Clarification:** SAM3D typically operates on 3D point clouds (RGB-D data). DWG is 2D/3D vector data.
- **Bridge:** We likely need to extrude 2D DWG floor plans into 3D meshes (e.g., "extrude walls by height") *before* running any 3D analysis, OR use SAM-2 (2D) on the rendered blueprint to identify rooms/objects, then generate the 3D model.
- **Recommendation:** Start with **SAM-2 on 2D renderings** of the DWG. It's faster and fits the current estimation logic.

## 3. Cost Estimation from Layers
**Logic:**
- Map DWG layers to Cost Database categories.
  - Layer `A-WALL` -> `Framing & Drywall`
  - Layer `E-POWR` -> `Electrical`
- Calculate linear footage (lines) and area (polylines).
- Feed into `pricing-engine.ts`.

## 4. Next Steps (Iterative)
1. **MVP:** Add Python script to `projects/construction-bid` to test `dwg` parsing.
2. **Integration:** Connect Next.js API to this script.
3. **UI:** Add Layer Selector in the Estimate View.
