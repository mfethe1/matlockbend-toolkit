import { describe, it, expect } from "vitest";
import {
  computeEarthwork,
  pointsToGrid,
  generateDesignSurface,
  generateSampleTerrain,
  estimateEarthworkCost,
  type TerrainGrid,
  type ElevationPoint,
} from "@/lib/earthwork-engine";

function makeGrid(elevations: number[][], cellSize: number = 10): TerrainGrid {
  return {
    origin: { x: 0, y: 0 },
    cellSize,
    cols: elevations[0].length,
    rows: elevations.length,
    elevations,
  };
}

describe("earthwork-engine", () => {
  describe("computeEarthwork", () => {
    it("computes pure cut scenario", () => {
      // Existing is 5 ft above design everywhere
      const existing = makeGrid([
        [105, 105, 105],
        [105, 105, 105],
        [105, 105, 105],
      ]);
      const design = makeGrid([
        [100, 100, 100],
        [100, 100, 100],
        [100, 100, 100],
      ]);
      const result = computeEarthwork(existing, design);
      expect(result.cutVolumeCY).toBeGreaterThan(0);
      expect(result.fillVolumeCY).toBe(0);
      expect(result.maxCutDepth).toBe(5);
      expect(result.maxFillDepth).toBe(0);
      expect(result.netVolumeCY).toBeGreaterThan(0);
      expect(result.exportVolumeCY).toBeGreaterThan(0);
      expect(result.importVolumeCY).toBe(0);
    });

    it("computes pure fill scenario", () => {
      const existing = makeGrid([
        [100, 100],
        [100, 100],
      ]);
      const design = makeGrid([
        [105, 105],
        [105, 105],
      ]);
      const result = computeEarthwork(existing, design);
      expect(result.cutVolumeCY).toBe(0);
      expect(result.fillVolumeCY).toBeGreaterThan(0);
      expect(result.maxFillDepth).toBe(5);
      expect(result.importVolumeCY).toBeGreaterThan(0);
    });

    it("computes mixed cut/fill", () => {
      const existing = makeGrid([
        [105, 100],
        [100, 95],
      ]);
      const design = makeGrid([
        [100, 100],
        [100, 100],
      ]);
      const result = computeEarthwork(existing, design);
      expect(result.cutVolumeCY).toBeGreaterThan(0);
      expect(result.fillVolumeCY).toBeGreaterThan(0);
      expect(result.cutAreaSF).toBeGreaterThan(0);
      expect(result.fillAreaSF).toBeGreaterThan(0);
    });

    it("handles balanced site (no cut or fill)", () => {
      const existing = makeGrid([
        [100, 100],
        [100, 100],
      ]);
      const design = makeGrid([
        [100, 100],
        [100, 100],
      ]);
      const result = computeEarthwork(existing, design);
      expect(result.cutVolumeCY).toBe(0);
      expect(result.fillVolumeCY).toBe(0);
      expect(result.isBalanced).toBe(true);
      expect(result.estimatedHaulCost).toBe(0);
    });

    it("applies compaction factor to fill", () => {
      const existing = makeGrid([[100]]);
      const design = makeGrid([[105]]);

      const noCompaction = computeEarthwork(existing, design, {
        compactionFactor: 1.0,
      });
      const withCompaction = computeEarthwork(existing, design, {
        compactionFactor: 1.3,
      });

      expect(withCompaction.fillVolumeCY).toBeGreaterThan(noCompaction.fillVolumeCY);
    });

    it("applies subgrade depth", () => {
      // Subgrade deepens the cut
      const existing = makeGrid([[102]]);
      const design = makeGrid([[100]]);

      const noSubgrade = computeEarthwork(existing, design);
      const withSubgrade = computeEarthwork(existing, design, {
        subgradeDepth: 12, // 12 inches = 1 ft deeper
      });

      expect(withSubgrade.cutVolumeCY).toBeGreaterThan(noSubgrade.cutVolumeCY);
    });

    it("generates cell data when requested", () => {
      const existing = makeGrid([
        [105, 100],
        [95, 100],
      ]);
      const design = makeGrid([
        [100, 100],
        [100, 100],
      ]);
      const result = computeEarthwork(existing, design, { includeCellData: true });
      expect(result.cellData).toBeDefined();
      expect(result.cellData!.length).toBe(4);

      const cutCells = result.cellData!.filter((c) => c.type === "cut");
      const fillCells = result.cellData!.filter((c) => c.type === "fill");
      const balancedCells = result.cellData!.filter((c) => c.type === "balanced");

      expect(cutCells.length).toBe(1);
      expect(fillCells.length).toBe(1);
      expect(balancedCells.length).toBe(2);
    });

    it("throws on grid dimension mismatch", () => {
      const existing = makeGrid([[100, 100]]);
      const design = makeGrid([[100, 100, 100]]);
      expect(() => computeEarthwork(existing, design)).toThrow("Grid dimensions mismatch");
    });

    it("computes correct volume for known geometry", () => {
      // 1 cell, 10x10 ft, 3 ft cut = 300 CF = ~11.11 CY
      const existing = makeGrid([[103]], 10);
      const design = makeGrid([[100]], 10);
      const result = computeEarthwork(existing, design);
      expect(result.cutVolumeCY).toBe(11); // 300/27 = 11.11 → rounded
    });

    it("computes haul cost", () => {
      const existing = makeGrid([
        [110, 110],
        [110, 110],
      ], 50);
      const design = makeGrid([
        [100, 100],
        [100, 100],
      ], 50);
      const result = computeEarthwork(existing, design);
      expect(result.estimatedHaulCost).toBeGreaterThan(0);
      expect(result.exportVolumeCY).toBeGreaterThan(0);
    });
  });

  describe("pointsToGrid", () => {
    it("converts scattered points to a grid", () => {
      const points: ElevationPoint[] = [
        { x: 0, y: 0, z: 100 },
        { x: 100, y: 0, z: 102 },
        { x: 0, y: 100, z: 101 },
        { x: 100, y: 100, z: 103 },
      ];
      const grid = pointsToGrid(points, 50);
      expect(grid.cols).toBeGreaterThanOrEqual(3);
      expect(grid.rows).toBeGreaterThanOrEqual(3);
      expect(grid.elevations[0][0]).toBeCloseTo(100, 0);
    });

    it("throws on empty points", () => {
      expect(() => pointsToGrid([], 10)).toThrow("No elevation points");
    });

    it("respects exact point elevations", () => {
      const points: ElevationPoint[] = [
        { x: 0, y: 0, z: 750 },
        { x: 50, y: 0, z: 760 },
        { x: 0, y: 50, z: 755 },
      ];
      const grid = pointsToGrid(points, 50);
      // Origin point should match exactly
      expect(grid.elevations[0][0]).toBeCloseTo(750, 1);
    });
  });

  describe("generateDesignSurface", () => {
    it("generates a sloped surface", () => {
      const existing = generateSampleTerrain(200, 200, 50);
      const design = generateDesignSurface(existing, 750, 1.5, "south");

      expect(design.cols).toBe(existing.cols);
      expect(design.rows).toBe(existing.rows);
      // First row should be highest (sloping south = downhill)
      expect(design.elevations[0][0]).toBeGreaterThan(
        design.elevations[design.rows - 1][0],
      );
    });

    it("preserves grid dimensions", () => {
      const existing = generateSampleTerrain(100, 100, 25);
      const design = generateDesignSurface(existing, 750);
      expect(design.cols).toBe(existing.cols);
      expect(design.rows).toBe(existing.rows);
      expect(design.cellSize).toBe(existing.cellSize);
    });
  });

  describe("generateSampleTerrain", () => {
    it("generates terrain with expected dimensions", () => {
      const grid = generateSampleTerrain(500, 400, 25);
      expect(grid.cols).toBe(21); // 500/25 + 1
      expect(grid.rows).toBe(17); // 400/25 + 1
      expect(grid.cellSize).toBe(25);
    });

    it("generates elevations around base elevation", () => {
      const grid = generateSampleTerrain(200, 200, 50, 750, 10);
      for (const row of grid.elevations) {
        for (const elev of row) {
          expect(elev).toBeGreaterThan(730); // base - relief
          expect(elev).toBeLessThan(770);    // base + relief
        }
      }
    });
  });

  describe("estimateEarthworkCost", () => {
    it("produces cost breakdown from earthwork result", () => {
      const existing = generateSampleTerrain(500, 500, 25, 750, 8);
      const design = generateDesignSurface(existing, 748);
      const earthwork = computeEarthwork(existing, design);
      const cost = estimateEarthworkCost(earthwork);

      expect(cost.totalCost).toBeGreaterThan(0);
      expect(cost.breakdown.length).toBeGreaterThan(0);

      // Verify breakdown items have required fields
      for (const item of cost.breakdown) {
        expect(item.item).toBeTruthy();
        expect(item.quantity).toBeGreaterThan(0);
        expect(item.unit).toBeTruthy();
        expect(item.unitCost).toBeGreaterThan(0);
        expect(item.total).toBeGreaterThan(0);
      }
    });

    it("includes haul cost for unbalanced site", () => {
      // All cut, no fill → export needed
      const existing = makeGrid([[110, 110], [110, 110]], 50);
      const design = makeGrid([[100, 100], [100, 100]], 50);
      const earthwork = computeEarthwork(existing, design);
      const cost = estimateEarthworkCost(earthwork);

      const haulItem = cost.breakdown.find((i) => i.item.includes("Haul"));
      expect(haulItem).toBeDefined();
      expect(haulItem!.total).toBeGreaterThan(0);
    });
  });
});
