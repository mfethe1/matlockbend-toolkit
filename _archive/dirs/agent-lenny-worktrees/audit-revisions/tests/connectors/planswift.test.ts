import { describe, it, expect } from "vitest";
import {
  parsePlanSwiftPageExport,
  parsePlanSwiftEstimatingExport,
  exportToPlanSwiftCSV,
  exportToPlanSwiftEstimatingCSV,
  detectPlanSwiftFormat,
  importPlanSwiftCSV,
} from "@/lib/connectors/planswift";

describe("PlanSwift Connector", () => {
  describe("parsePlanSwiftPageExport", () => {
    it("parses standard page export CSV", () => {
      const csv = `Page,Digitizer Item,Item Number,Takeoff Value,Units,Color
Sheet C-1,8in PVC Sewer Main,1,1250,LF,Red
Sheet C-1,48in Manhole,2,5,EA,Blue
Sheet C-2,6in Water Main,3,800,LF,Green`;

      const items = parsePlanSwiftPageExport(csv);
      expect(items).toHaveLength(3);
      expect(items[0].description).toContain("8in PVC Sewer Main");
      expect(items[0].quantity).toBe(1250);
      expect(items[0].unit).toBe("LF");
      expect(items[1].quantity).toBe(5);
      expect(items[1].unit).toBe("EA");
    });

    it("filters out zero-quantity rows", () => {
      const csv = `Page,Digitizer Item,Item Number,Takeoff Value,Units,Color
Sheet 1,Concrete Slab,1,500,SF,Gray
Sheet 1,Empty Item,2,0,EA,`;

      const items = parsePlanSwiftPageExport(csv);
      expect(items).toHaveLength(1);
    });

    it("auto-detects CSI categories from item names", () => {
      const csv = `Page,Digitizer Item,Item Number,Takeoff Value,Units,Color
Sheet 1,Concrete Foundation,1,200,CY,Gray
Sheet 1,Electrical Conduit Run,2,450,LF,Yellow
Sheet 1,Roofing Membrane,3,3500,SF,Black`;

      const items = parsePlanSwiftPageExport(csv);
      expect(items[0].category).toBe("Concrete");
      expect(items[1].category).toBe("Electrical");
      expect(items[2].category).toBe("Thermal & Moisture");
    });
  });

  describe("parsePlanSwiftEstimatingExport", () => {
    it("parses estimating tab export with flexible columns", () => {
      const csv = `Item Name,Quantity,Units,Assembly
Excavation - Trench,500,CY,Earthwork
8in DIP Water Main,1200,LF,Utilities
Fire Hydrant Assembly,4,EA,Fire Protection`;

      const items = parsePlanSwiftEstimatingExport(csv);
      expect(items).toHaveLength(3);
      expect(items[0].description).toBe("Excavation - Trench");
      expect(items[0].quantity).toBe(500);
      expect(items[0].category).toBe("Earthwork");
    });
  });

  describe("detectPlanSwiftFormat", () => {
    it("detects page export format", () => {
      const csv = "Page,Digitizer Item,Item Number,Takeoff Value,Units,Color\n";
      expect(detectPlanSwiftFormat(csv)).toBe("page-export");
    });

    it("detects estimating export format", () => {
      const csv = "Item Name,Quantity,Units\n";
      expect(detectPlanSwiftFormat(csv)).toBe("estimating-export");
    });

    it("returns unknown for unrecognized format", () => {
      const csv = "Random,Columns,Here\n";
      expect(detectPlanSwiftFormat(csv)).toBe("unknown");
    });
  });

  describe("exportToPlanSwiftCSV", () => {
    it("exports line items to PlanSwift page format", () => {
      const items = [
        { id: "1", category: "Concrete", description: "4\" Slab on Grade", quantity: 500, unit: "SF", unitCost: 12, totalCost: 6000, confidence: 0.95, source: "ai" },
        { id: "2", category: "Earthwork", description: "Trench Excavation", quantity: 200, unit: "CY", unitCost: 25, totalCost: 5000, confidence: 0.90, source: "ai" },
      ];

      const csv = exportToPlanSwiftCSV(items as any, "Test Project");
      const lines = csv.split("\n");
      expect(lines[0]).toBe("Page,Digitizer Item,Item Number,Takeoff Value,Units,Color");
      expect(lines).toHaveLength(3);
      expect(lines[1]).toContain("Test Project");
      expect(lines[1]).toContain("4\" Slab on Grade");
    });
  });

  describe("importPlanSwiftCSV (auto-detect)", () => {
    it("auto-detects and parses page export", () => {
      const csv = `Page,Digitizer Item,Item Number,Takeoff Value,Units,Color
Sheet 1,Concrete Footing,1,100,CY,Gray`;

      const items = importPlanSwiftCSV(csv);
      expect(items).toHaveLength(1);
      expect(items[0].source).toBe("planswift-import");
    });
  });
});
