# H23 World-Model Data Path Hardening

**Date:** 2026-02-28  
**Agent:** Winnie (Product/Frontend lane)  
**Commit:** b143e43e1482145bd66153b9426fa340a06705b5  
**Status:** DONE ✅

## Summary

Hardened the BuildBid world-model pipeline (`/api/vision/extract-3d`) against messy real-world inputs.

## Changes Shipped

### a) Bounding-Box Fallback (`src/lib/world-model-utils.ts`)
- `buildBoundingBoxFallback(lotCount)` generates rectangular grid polygons when Gemini returns empty/null lot data.
- Route now always returns 4 placeholder lots if extraction yields zero lots, ensuring the 3D viewer never renders blank.

### b) Georeferencing Validation (`src/lib/world-model-utils.ts`)
- `validateUSAGeoreferencing(lat, lng)` validates bounds: lng ∈ [-180, -60], lat ∈ [20, 72].
- Route returns HTTP 422 with helpful error message if coordinates are outside USA bounds.
- Validation is optional (only triggered if lat/lng provided in request body).

### c) Utility Extraction Retry (`src/app/api/vision/extract-3d/route.ts`)
- `extractUtilitiesWithRetry()` tries full detailed prompt first, then simplified prompt if result is empty.
- Returns empty array (never throws) if both attempts fail or return no data.

### Health-Check Endpoint (`src/app/api/vision/world-model-health/route.ts`)
- GET `/api/vision/world-model-health`
- Returns: `{"status":"ok","extractionCapable":true,"lastTestAt":"<ISO timestamp>"}`
- Confirms Gemini API key presence without leaking key value.

### Unit Tests (`tests/world-model-hardening.test.ts`)
- 11 tests total, all passing
- Covers: bounding-box polygon count/shape, georef valid/invalid coordinates, utility retry logic

## Test Results
```
✓ tests/world-model-hardening.test.ts (11 tests) 3ms
Test Files: 1 passed (1)
Tests: 11 passed (11)
```

## Build
Production build passes — `/api/vision/world-model-health` confirmed in route table.

## Files Changed
- `src/app/api/vision/extract-3d/route.ts` — hardened with fallback + georef + retry
- `src/app/api/vision/world-model-health/route.ts` — new health endpoint
- `src/lib/world-model-utils.ts` — shared utilities (georef validation + bbox fallback)
- `tests/world-model-hardening.test.ts` — 11 unit tests
