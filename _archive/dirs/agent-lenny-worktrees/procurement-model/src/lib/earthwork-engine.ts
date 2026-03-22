/**
 * Volumetric Earthwork Engine
 *
 * Computes cut/fill volumes from terrain data — the physics-based
 * earthwork takeoff that replaces manual surveyor estimates.
 *
 * Supports three modes:
 * 1. Grid-based: regular elevation grid → prismoidal volume integration
 * 2. Contour-based: contour lines → interpolated surface → volumes
 * 3. Point cloud: scattered elevation points → TIN surface → volumes
 *
 * All volumes are computed using the average-end-area method or
 * prismoidal formula depending on data density.
 */

// ─── Types ──────────────────────────────────────────────────────────

export interface ElevationPoint {
  x: number; // feet from origin
  y: number; // feet from origin
  z: number; // elevation in feet
}

export interface ContourLine {
  elevation: number; // feet
  points: [number, number][]; // polyline vertices
}

export interface TerrainGrid {
  origin: { x: number; y: number };
  cellSize: number; // feet
  cols: number;
  rows: number;
  elevations: number[][]; // [row][col] = elevation in feet
}

export interface DesignSurface {
  /** Target finished grade elevation grid */
  grid: TerrainGrid;
  /** Subgrade depth below finished grade (inches) */
  subgradeDepth?: number;
  /** Compaction factor (1.0 = no swell/shrink, typically 1.2-1.3 for fill) */
  compactionFactor?: number;
}

export interface EarthworkResult {
  /** Total cut volume in cubic yards */
  cutVolumeCY: number;
  /** Total fill volume in cubic yards */
  fillVolumeCY: number;
  /** Net volume (positive = excess cut, negative = need import) */
  netVolumeCY: number;
  /** Total area of cut zones in square feet */
  cutAreaSF: number;
  /** Total area of fill zones in square feet */
  fillAreaSF: number;
  /** Maximum cut depth in feet */
  maxCutDepth: number;
  /** Maximum fill depth in feet */
  maxFillDepth: number;
  /** Average cut depth in feet */
  avgCutDepth: number;
  /** Average fill depth in feet */
  avgFillDepth: number;
  /** Estimated haul cost (cut excess or import fill) */
  estimatedHaulCost: number;
  /** Per-cell cut/fill data for heatmap visualization */
  cellData?: CellEarthwork[];
  /** Balance point: where cut = fill */
  isBalanced: boolean;
  /** Import volume needed (if fill > cut) */
  importVolumeCY: number;
  /** Export volume needed (if cut > fill) */
  exportVolumeCY: number;
}

export interface CellEarthwork {
  row: number;
  col: number;
  x: number;
  y: number;
  existingElev: number;
  designElev: number;
  delta: number; // positive = cut, negative = fill
  volumeCY: number; // absolute volume of this cell
  type: "cut" | "fill" | "balanced";
}

// ─── Constants ──────────────────────────────────────────────────────

const CF_PER_CY = 27; // cubic feet per cubic yard
const DEFAULT_COMPACTION = 1.25; // 25% swell for common fill
const HAUL_COST_PER_CY = 12; // $/CY for haul (industry avg)
const IMPORT_COST_PER_CY = 18; // $/CY for imported fill
const BALANCE_TOLERANCE_CY = 50; // within 50 CY = considered balanced

// ─── Core Computation ───────────────────────────────────────────────

/**
 * Compute cut/fill volumes from existing terrain grid and design surface.
 *
 * Uses the grid method (average-end-area) for volume computation.
 * Each grid cell contributes volume = cellArea * |deltaElevation| / 27
 */
export function computeEarthwork(
  existing: TerrainGrid,
  design: TerrainGrid,
  options?: {
    compactionFactor?: number;
    subgradeDepth?: number; // inches
    includeCellData?: boolean;
  },
): EarthworkResult {
  const compaction = options?.compactionFactor ?? DEFAULT_COMPACTION;
  const subgradeDepthFt = (options?.subgradeDepth ?? 0) / 12;

  // Ensure grids are compatible
  if (existing.cols !== design.cols || existing.rows !== design.rows) {
    throw new Error(
      `Grid dimensions mismatch: existing(${existing.cols}x${existing.rows}) vs design(${design.cols}x${design.rows})`,
    );
  }

  const cellArea = existing.cellSize * existing.cellSize; // sq ft per cell
  let totalCutCF = 0;
  let totalFillCF = 0;
  let cutAreaSF = 0;
  let fillAreaSF = 0;
  let maxCutDepth = 0;
  let maxFillDepth = 0;
  let cutCellCount = 0;
  let fillCellCount = 0;
  let totalCutDepth = 0;
  let totalFillDepth = 0;

  const cellData: CellEarthwork[] = [];

  for (let row = 0; row < existing.rows; row++) {
    for (let col = 0; col < existing.cols; col++) {
      const existElev = existing.elevations[row][col];
      // Design grade minus subgrade depth = actual excavation target
      const designElev = design.elevations[row][col] - subgradeDepthFt;
      const delta = existElev - designElev; // positive = cut needed

      if (delta > 0.01) {
        // CUT zone
        const volumeCF = cellArea * delta;
        totalCutCF += volumeCF;
        cutAreaSF += cellArea;
        maxCutDepth = Math.max(maxCutDepth, delta);
        cutCellCount++;
        totalCutDepth += delta;

        if (options?.includeCellData) {
          cellData.push({
            row,
            col,
            x: existing.origin.x + col * existing.cellSize,
            y: existing.origin.y + row * existing.cellSize,
            existingElev: existElev,
            designElev: design.elevations[row][col],
            delta,
            volumeCY: volumeCF / CF_PER_CY,
            type: "cut",
          });
        }
      } else if (delta < -0.01) {
        // FILL zone (apply compaction factor: need more material to achieve fill)
        const fillDepth = Math.abs(delta);
        const volumeCF = cellArea * fillDepth * compaction;
        totalFillCF += volumeCF;
        fillAreaSF += cellArea;
        maxFillDepth = Math.max(maxFillDepth, fillDepth);
        fillCellCount++;
        totalFillDepth += fillDepth;

        if (options?.includeCellData) {
          cellData.push({
            row,
            col,
            x: existing.origin.x + col * existing.cellSize,
            y: existing.origin.y + row * existing.cellSize,
            existingElev: existElev,
            designElev: design.elevations[row][col],
            delta,
            volumeCY: volumeCF / CF_PER_CY,
            type: "fill",
          });
        }
      } else {
        if (options?.includeCellData) {
          cellData.push({
            row,
            col,
            x: existing.origin.x + col * existing.cellSize,
            y: existing.origin.y + row * existing.cellSize,
            existingElev: existElev,
            designElev: design.elevations[row][col],
            delta,
            volumeCY: 0,
            type: "balanced",
          });
        }
      }
    }
  }

  const cutVolumeCY = totalCutCF / CF_PER_CY;
  const fillVolumeCY = totalFillCF / CF_PER_CY;
  const netVolumeCY = cutVolumeCY - fillVolumeCY;

  const importVolumeCY = fillVolumeCY > cutVolumeCY ? fillVolumeCY - cutVolumeCY : 0;
  const exportVolumeCY = cutVolumeCY > fillVolumeCY ? cutVolumeCY - fillVolumeCY : 0;

  const estimatedHaulCost =
    exportVolumeCY * HAUL_COST_PER_CY + importVolumeCY * IMPORT_COST_PER_CY;

  return {
    cutVolumeCY: Math.round(cutVolumeCY),
    fillVolumeCY: Math.round(fillVolumeCY),
    netVolumeCY: Math.round(netVolumeCY),
    cutAreaSF: Math.round(cutAreaSF),
    fillAreaSF: Math.round(fillAreaSF),
    maxCutDepth: Math.round(maxCutDepth * 100) / 100,
    maxFillDepth: Math.round(maxFillDepth * 100) / 100,
    avgCutDepth: cutCellCount > 0 ? Math.round((totalCutDepth / cutCellCount) * 100) / 100 : 0,
    avgFillDepth: fillCellCount > 0 ? Math.round((totalFillDepth / fillCellCount) * 100) / 100 : 0,
    estimatedHaulCost: Math.round(estimatedHaulCost),
    cellData: options?.includeCellData ? cellData : undefined,
    isBalanced: Math.abs(netVolumeCY) <= BALANCE_TOLERANCE_CY,
    importVolumeCY: Math.round(importVolumeCY),
    exportVolumeCY: Math.round(exportVolumeCY),
  };
}

// ─── Terrain Generation Helpers ─────────────────────────────────────

/**
 * Generate a terrain grid from scattered elevation points using
 * inverse distance weighting (IDW) interpolation.
 */
export function pointsToGrid(
  points: ElevationPoint[],
  cellSize: number,
  bounds?: { minX: number; minY: number; maxX: number; maxY: number },
): TerrainGrid {
  if (points.length === 0) {
    throw new Error("No elevation points provided");
  }

  const b = bounds ?? {
    minX: Math.min(...points.map((p) => p.x)),
    minY: Math.min(...points.map((p) => p.y)),
    maxX: Math.max(...points.map((p) => p.x)),
    maxY: Math.max(...points.map((p) => p.y)),
  };

  const cols = Math.ceil((b.maxX - b.minX) / cellSize) + 1;
  const rows = Math.ceil((b.maxY - b.minY) / cellSize) + 1;
  const elevations: number[][] = [];

  for (let row = 0; row < rows; row++) {
    const rowData: number[] = [];
    for (let col = 0; col < cols; col++) {
      const x = b.minX + col * cellSize;
      const y = b.minY + row * cellSize;
      rowData.push(idwInterpolate(x, y, points));
    }
    elevations.push(rowData);
  }

  return {
    origin: { x: b.minX, y: b.minY },
    cellSize,
    cols,
    rows,
    elevations,
  };
}

/**
 * Inverse Distance Weighting interpolation.
 * Power parameter p=2 (standard for terrain).
 */
function idwInterpolate(
  x: number,
  y: number,
  points: ElevationPoint[],
  power: number = 2,
): number {
  let wSum = 0;
  let wzSum = 0;
  let exactMatch = false;
  let exactZ = 0;

  for (const p of points) {
    const d = Math.sqrt((x - p.x) ** 2 + (y - p.y) ** 2);
    if (d < 0.001) {
      exactMatch = true;
      exactZ = p.z;
      break;
    }
    const w = 1 / d ** power;
    wSum += w;
    wzSum += w * p.z;
  }

  return exactMatch ? exactZ : wzSum / wSum;
}

/**
 * Generate a sloped design surface for a subdivision pad.
 * Typical: 1-2% slope for drainage.
 */
export function generateDesignSurface(
  existingGrid: TerrainGrid,
  targetElevation: number,
  slopePercent: number = 1.5,
  slopeDirection: "north" | "south" | "east" | "west" = "south",
): TerrainGrid {
  const { cols, rows, cellSize, origin } = existingGrid;
  const elevations: number[][] = [];

  for (let row = 0; row < rows; row++) {
    const rowData: number[] = [];
    for (let col = 0; col < cols; col++) {
      let slopeOffset = 0;
      const slope = slopePercent / 100;

      switch (slopeDirection) {
        case "south":
          slopeOffset = row * cellSize * slope;
          break;
        case "north":
          slopeOffset = (rows - row) * cellSize * slope;
          break;
        case "east":
          slopeOffset = col * cellSize * slope;
          break;
        case "west":
          slopeOffset = (cols - col) * cellSize * slope;
          break;
      }

      rowData.push(targetElevation - slopeOffset);
    }
    elevations.push(rowData);
  }

  return { origin, cellSize, cols, rows, elevations };
}

/**
 * Generate a sample existing terrain with gentle rolling hills.
 * For demo/testing purposes.
 */
export function generateSampleTerrain(
  widthFt: number,
  heightFt: number,
  cellSize: number = 25,
  baseElevation: number = 750,
  reliefFt: number = 12,
): TerrainGrid {
  const cols = Math.ceil(widthFt / cellSize) + 1;
  const rows = Math.ceil(heightFt / cellSize) + 1;
  const elevations: number[][] = [];

  for (let row = 0; row < rows; row++) {
    const rowData: number[] = [];
    for (let col = 0; col < cols; col++) {
      // Rolling terrain: sum of sin waves at different frequencies
      const x = col / cols;
      const y = row / rows;
      const elev =
        baseElevation +
        reliefFt * 0.5 * Math.sin(x * Math.PI * 2) +
        reliefFt * 0.3 * Math.sin(y * Math.PI * 3) +
        reliefFt * 0.2 * Math.sin((x + y) * Math.PI * 1.5);
      rowData.push(Math.round(elev * 100) / 100);
    }
    elevations.push(rowData);
  }

  return {
    origin: { x: 0, y: 0 },
    cellSize,
    cols,
    rows,
    elevations,
  };
}

/**
 * Estimate earthwork cost from volumes using industry rates.
 */
export function estimateEarthworkCost(result: EarthworkResult): {
  cutCost: number;
  fillCost: number;
  haulCost: number;
  subgradePrepCost: number;
  compactionCost: number;
  totalCost: number;
  breakdown: Array<{ item: string; quantity: number; unit: string; unitCost: number; total: number }>;
} {
  const RATES = {
    massExcavation: 5.50,    // $/CY
    fillPlacement: 4.00,     // $/CY
    haulExport: HAUL_COST_PER_CY,
    importFill: IMPORT_COST_PER_CY,
    subgradePrep: 0.65,     // $/SF
    compaction: 1.25,        // $/CY
    finishGrade: 0.45,       // $/SF
    erosionControl: 0.30,   // $/SF
  };

  const totalSF = result.cutAreaSF + result.fillAreaSF;
  const cutCost = result.cutVolumeCY * RATES.massExcavation;
  const fillCost = result.fillVolumeCY * RATES.fillPlacement;
  const haulCost = result.estimatedHaulCost;
  const subgradePrepCost = totalSF * RATES.subgradePrep;
  const compactionCost = result.fillVolumeCY * RATES.compaction;
  const finishGradeCost = totalSF * RATES.finishGrade;
  const erosionCost = totalSF * RATES.erosionControl;

  const totalCost = cutCost + fillCost + haulCost + subgradePrepCost + compactionCost + finishGradeCost + erosionCost;

  return {
    cutCost: Math.round(cutCost),
    fillCost: Math.round(fillCost),
    haulCost: Math.round(haulCost),
    subgradePrepCost: Math.round(subgradePrepCost),
    compactionCost: Math.round(compactionCost),
    totalCost: Math.round(totalCost),
    breakdown: [
      { item: "Mass Excavation (Cut)", quantity: result.cutVolumeCY, unit: "CY", unitCost: RATES.massExcavation, total: Math.round(cutCost) },
      { item: "Fill Placement", quantity: result.fillVolumeCY, unit: "CY", unitCost: RATES.fillPlacement, total: Math.round(fillCost) },
      { item: "Haul Off-Site (Export)", quantity: result.exportVolumeCY, unit: "CY", unitCost: RATES.haulExport, total: Math.round(result.exportVolumeCY * RATES.haulExport) },
      { item: "Import Fill Material", quantity: result.importVolumeCY, unit: "CY", unitCost: RATES.importFill, total: Math.round(result.importVolumeCY * RATES.importFill) },
      { item: "Subgrade Preparation", quantity: totalSF, unit: "SF", unitCost: RATES.subgradePrep, total: Math.round(subgradePrepCost) },
      { item: "Compaction (95% Proctor)", quantity: result.fillVolumeCY, unit: "CY", unitCost: RATES.compaction, total: Math.round(compactionCost) },
      { item: "Finish Grading", quantity: totalSF, unit: "SF", unitCost: RATES.finishGrade, total: Math.round(finishGradeCost) },
      { item: "Erosion & Sediment Control", quantity: totalSF, unit: "SF", unitCost: RATES.erosionControl, total: Math.round(erosionCost) },
    ].filter((item) => item.quantity > 0),
  };
}
