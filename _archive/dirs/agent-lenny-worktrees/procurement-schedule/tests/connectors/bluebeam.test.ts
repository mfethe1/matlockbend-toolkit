import { describe, it, expect } from "vitest";
import {
  parseBluebeamMarkupCSV,
  bluebeamMarkupsToLineItems,
  exportToBluebeamCSV,
  getBluebeamAuthUrl,
} from "@/lib/connectors/bluebeam";

describe("Bluebeam Connector", () => {
  describe("parseBluebeamMarkupCSV", () => {
    it("parses markup summary CSV with measurements", () => {
      const csv = `Subject,Label,Page Label,Author,Date,Measurement,Color
Area,Concrete Slab,Sheet S-1,John Doe,2026-03-01,2500 SF,Gray
Length,8in Sewer Pipe,Sheet C-1,Jane Smith,2026-03-01,1200 LF,Red
Count,Manholes,Sheet C-2,Jane Smith,2026-03-01,8 EA,Blue`;

      const markups = parseBluebeamMarkupCSV(csv);
      expect(markups).toHaveLength(3);
      expect(markups[0].subject).toBe("Area");
      expect(markups[0].label).toBe("Concrete Slab");
      expect(markups[0].measurementValue).toBe(2500);
      expect(markups[0].measurementUnit).toBe("SF");
      expect(markups[1].measurementValue).toBe(1200);
    });

    it("filters out markups with no measurement", () => {
      const csv = `Subject,Label,Page Label,Author,Date,Measurement,Color
Text,Note about specs,Sheet 1,Author,2026-03-01,,Yellow
Area,Floor Area,Sheet 1,Author,2026-03-01,500 SF,Blue`;

      const markups = parseBluebeamMarkupCSV(csv);
      expect(markups).toHaveLength(1);
      expect(markups[0].label).toBe("Floor Area");
    });
  });

  describe("bluebeamMarkupsToLineItems", () => {
    it("converts markups to line items and groups by subject+label", () => {
      const markups = [
        { subject: "Area", label: "Concrete Slab", pageLabel: "S-1", author: "A", measurement: "1000 SF", measurementValue: 1000, measurementUnit: "SF", color: "" },
        { subject: "Area", label: "Concrete Slab", pageLabel: "S-2", author: "A", measurement: "500 SF", measurementValue: 500, measurementUnit: "SF", color: "" },
        { subject: "Length", label: "Pipe Run", pageLabel: "C-1", author: "B", measurement: "800 LF", measurementValue: 800, measurementUnit: "LF", color: "" },
      ];

      const items = bluebeamMarkupsToLineItems(markups);
      expect(items).toHaveLength(2);
      // Should consolidate the two concrete slab entries
      const slab = items.find((i) => i.description?.includes("Concrete Slab"));
      expect(slab?.quantity).toBe(1500);
      expect(slab?.description).toContain("S-1");
      expect(slab?.description).toContain("S-2");
    });

    it("assigns high confidence for manual Bluebeam measurements", () => {
      const markups = [
        { subject: "Area", label: "Test", pageLabel: "", author: "", measurement: "100 SF", measurementValue: 100, measurementUnit: "SF", color: "" },
      ];
      const items = bluebeamMarkupsToLineItems(markups);
      expect(items[0].confidence).toBeGreaterThanOrEqual(0.9);
    });
  });

  describe("exportToBluebeamCSV", () => {
    it("exports line items to Bluebeam markup summary format", () => {
      const items = [
        { id: "1", category: "Concrete", description: "Slab on Grade", quantity: 2000, unit: "SF", unitCost: 12, totalCost: 24000, confidence: 0.95, source: "ai" },
      ];

      const csv = exportToBluebeamCSV(items as any, "Creek Park Project");
      const lines = csv.split("\n");
      expect(lines[0]).toBe("Subject,Label,Page Label,Author,Date,Measurement,Color,Status");
      expect(lines[1]).toContain("Concrete");
      expect(lines[1]).toContain("Slab on Grade");
      expect(lines[1]).toContain("2000 SF");
    });
  });

  describe("getBluebeamAuthUrl", () => {
    it("generates correct OAuth URL", () => {
      const url = getBluebeamAuthUrl({
        clientId: "test-client",
        clientSecret: "secret",
        redirectUri: "https://buildbid.app/auth/bluebeam/callback",
      }, "random-state");

      expect(url).toContain("client_id=test-client");
      expect(url).toContain("state=random-state");
      expect(url).toContain("response_type=code");
    });
  });
});
