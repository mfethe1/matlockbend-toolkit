/**
 * world-model-utils.ts
 * Shared utilities for the world-model data pipeline (H23 hardening).
 */

// ─── Georeferencing Validation ────────────────────────────────────────────────
export const USA_LNG_MIN = -180;
export const USA_LNG_MAX = -60;
export const USA_LAT_MIN = 20;
export const USA_LAT_MAX = 72;

export function validateUSAGeoreferencing(
  lat: number,
  lng: number
): { valid: boolean; error?: string } {
  if (typeof lat !== "number" || typeof lng !== "number" || isNaN(lat) || isNaN(lng)) {
    return { valid: false, error: "Lat/lng must be valid numbers." };
  }
  if (lng < USA_LNG_MIN || lng > USA_LNG_MAX) {
    return {
      valid: false,
      error: `Longitude ${lng} is outside USA bounds (${USA_LNG_MIN} to ${USA_LNG_MAX}). Please provide a site plan within the United States.`,
    };
  }
  if (lat < USA_LAT_MIN || lat > USA_LAT_MAX) {
    return {
      valid: false,
      error: `Latitude ${lat} is outside USA bounds (${USA_LAT_MIN} to ${USA_LAT_MAX}). Please provide a site plan within the United States.`,
    };
  }
  return { valid: true };
}

// ─── Bounding-Box Fallback ────────────────────────────────────────────────────
/**
 * When polygon extraction returns empty/null, generate simple rectangular
 * bounding-box polygons so the 3D viewer always has something to render.
 */
export function buildBoundingBoxFallback(
  lotCount: number,
  colWidth = 8,
  rowHeight = 6,
  cols = 4
): [number, number][][] {
  return Array.from({ length: lotCount }, (_, i) => {
    const col = i % cols;
    const row = Math.floor(i / cols);
    const x0 = col * colWidth + 1;
    const y0 = row * rowHeight + 1;
    const x1 = x0 + colWidth - 2;
    const y1 = y0 + rowHeight - 2;
    return [
      [x0 / 5, y0 / 5],
      [x1 / 5, y0 / 5],
      [x1 / 5, y1 / 5],
      [x0 / 5, y1 / 5],
    ] as [number, number][];
  });
}
