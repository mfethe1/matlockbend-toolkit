/**
 * QuickBooks Connector Tests
 *
 * Tests the OAuth URL generation, estimate-to-invoice conversion,
 * QBO item-to-LineItem mapping, CSV import, and health check logic.
 */

import { describe, it, expect, vi } from "vitest";
import {
  getQuickBooksAuthUrl,
  estimateToInvoiceLines,
  qboItemsToLineItems,
  type QBOItem,
  type QuickBooksTokens,
} from "@/lib/connectors/quickbooks";
import { parseQuickBooksItemCSV } from "@/lib/connectors/quickbooks-csv";
import type { Estimate, LineItem } from "@/types/estimate";

// ─── OAuth URL Generation ─────────────────────────────────────────────────────

describe("getQuickBooksAuthUrl", () => {
  it("generates a valid Intuit OAuth URL with all required params", () => {
    const url = getQuickBooksAuthUrl(
      {
        clientId: "test-client-id",
        clientSecret: "test-secret",
        redirectUri: "https://buildbid.app/api/integrations/quickbooks/auth/callback",
      },
      "csrf-state-123"
    );

    expect(url).toContain("https://appcenter.intuit.com/connect/oauth2");
    expect(url).toContain("client_id=test-client-id");
    expect(url).toContain("response_type=code");
    expect(url).toContain("scope=com.intuit.quickbooks.accounting");
    expect(url).toContain("state=csrf-state-123");
    expect(url).toContain(encodeURIComponent("https://buildbid.app/api/integrations/quickbooks/auth/callback"));
  });
});

// ─── Estimate → Invoice Line Conversion ───────────────────────────────────────

describe("estimateToInvoiceLines", () => {
  const mockEstimate: Estimate = {
    id: "est-001",
    projectName: "Test Project",
    createdAt: "2026-03-07T00:00:00Z",
    status: "finalized",
    rooms: [],
    lineItems: [
      {
        id: "li-1",
        category: "Concrete",
        description: "Foundation pour",
        quantity: 500,
        unit: "sqft",
        unitCost: 12.5,
        totalCost: 6250,
        confidence: 0.9,
        source: "ai",
      },
      {
        id: "li-2",
        category: "Framing",
        description: "Wood framing package",
        quantity: 1,
        unit: "ls",
        unitCost: 15000,
        totalCost: 15000,
        confidence: 0.85,
        source: "ai",
        costCode: "06100",
      },
      {
        id: "li-3",
        category: "Electrical",
        description: "Rough-in electrical",
        quantity: 2000,
        unit: "sqft",
        unitCost: 8.75,
        totalCost: 17500,
        confidence: 0.8,
        source: "cost-db",
      },
    ],
    subtotal: 38750,
    markup: 15,
    total: 44562.5,
    confidence: 0.85,
    lowRange: 37000,
    highRange: 50000,
    blueprintUrl: "https://example.com/plans.pdf",
  };

  it("converts all line items to QBO invoice lines", () => {
    const lines = estimateToInvoiceLines(mockEstimate);
    expect(lines).toHaveLength(3);
  });

  it("maps quantity, unit cost, and total correctly", () => {
    const lines = estimateToInvoiceLines(mockEstimate);
    expect(lines[0].Amount).toBe(6250);
    expect(lines[0].SalesItemLineDetail.UnitPrice).toBe(12.5);
    expect(lines[0].SalesItemLineDetail.Qty).toBe(500);
  });

  it("includes category and description in line description", () => {
    const lines = estimateToInvoiceLines(mockEstimate);
    expect(lines[0].Description).toContain("Concrete");
    expect(lines[0].Description).toContain("Foundation pour");
  });

  it("includes cost code when present", () => {
    const lines = estimateToInvoiceLines(mockEstimate);
    expect(lines[1].Description).toContain("06100");
  });

  it("sets DetailType to SalesItemLineDetail", () => {
    const lines = estimateToInvoiceLines(mockEstimate);
    lines.forEach((line) => {
      expect(line.DetailType).toBe("SalesItemLineDetail");
    });
  });
});

// ─── QBO Items → LineItems ────────────────────────────────────────────────────

describe("qboItemsToLineItems", () => {
  const mockItems: QBOItem[] = [
    {
      Id: "1",
      Name: "Concrete Mix",
      Description: "80lb bag ready-mix concrete",
      Type: "NonInventory",
      UnitPrice: 6.5,
      Active: true,
      FullyQualifiedName: "Materials:Concrete Mix",
    },
    {
      Id: "2",
      Name: "Electrical Conduit",
      Description: '1/2" EMT conduit 10ft',
      Type: "Inventory",
      UnitPrice: 3.25,
      PurchaseCost: 1.8,
      Active: true,
    },
    {
      Id: "3",
      Name: "Inactive Item",
      Type: "Service",
      Active: false, // should be filtered out
    },
    {
      Id: "4",
      Name: "Category Header",
      Type: "Category", // should be filtered out
      Active: true,
    },
    {
      Id: "5",
      Name: "Plumbing Labor",
      Description: "Journeyman plumber hourly rate",
      Type: "Service",
      UnitPrice: 85,
      Active: true,
    },
  ];

  it("filters out inactive items and categories", () => {
    const items = qboItemsToLineItems(mockItems);
    expect(items).toHaveLength(3);
    expect(items.find((i) => i.description?.includes("Inactive"))).toBeUndefined();
    expect(items.find((i) => i.description?.includes("Category"))).toBeUndefined();
  });

  it("auto-categorizes based on item name/description", () => {
    const items = qboItemsToLineItems(mockItems);
    const concrete = items.find((i) => i.id === "qbo-import-1");
    const electrical = items.find((i) => i.id === "qbo-import-2");
    const plumbing = items.find((i) => i.id === "qbo-import-5");

    expect(concrete?.category).toBe("Concrete");
    expect(electrical?.category).toBe("Electrical");
    expect(plumbing?.category).toBe("Plumbing");
  });

  it("uses UnitPrice over PurchaseCost when both available", () => {
    const items = qboItemsToLineItems(mockItems);
    const conduit = items.find((i) => i.id === "qbo-import-2");
    expect(conduit?.unitCost).toBe(3.25);
  });

  it("sets source to quickbooks-import", () => {
    const items = qboItemsToLineItems(mockItems);
    items.forEach((item) => {
      expect(item.source).toBe("quickbooks-import");
    });
  });

  it("sets high confidence for QBO data", () => {
    const items = qboItemsToLineItems(mockItems);
    items.forEach((item) => {
      expect(item.confidence).toBeGreaterThanOrEqual(0.9);
    });
  });
});

// ─── CSV Import ───────────────────────────────────────────────────────────────

describe("parseQuickBooksItemCSV", () => {
  it("parses a standard QBO Products & Services export", () => {
    const csv = `Name,SKU,Type,Sales Description,Sales Price,Cost,Qty on Hand
"Concrete Ready Mix","CON-001","NonInventory","80lb bag ready-mix concrete","$6.50","$3.20","0"
"Framing Lumber 2x4","LUM-002","Inventory","2x4x8 SPF #2 Stud","$4.75","$2.50","150"
"Electrical Panel","ELC-003","NonInventory","200A main breaker panel","$185.00","$95.00","0"`;

    const items = parseQuickBooksItemCSV(csv);
    expect(items).toHaveLength(3);

    expect(items[0].description).toContain("concrete");
    expect(items[0].unitCost).toBe(6.5);
    expect(items[0].category).toBe("Concrete");
    expect(items[0].costCode).toBe("CON-001");

    expect(items[1].category).toBe("Wood, Plastics & Composites");
    expect(items[1].unitCost).toBe(4.75);
    expect(items[1].quantity).toBe(150);

    expect(items[2].category).toBe("Electrical");
    expect(items[2].unitCost).toBe(185);
  });

  it("handles items with zero price (filters them out)", () => {
    const csv = `Name,Type,Sales Price,Cost
"Empty Item","Service","$0.00","$0.00"
"Valid Item","Service","$50.00","$25.00"`;

    const items = parseQuickBooksItemCSV(csv);
    expect(items).toHaveLength(1);
    expect(items[0].description).toBe("Valid Item");
  });

  it("returns empty array for empty/header-only CSV", () => {
    expect(parseQuickBooksItemCSV("")).toEqual([]);
    expect(parseQuickBooksItemCSV("Name,Price")).toEqual([]);
  });

  it("handles alternate column names", () => {
    const csv = `Product/Service,Rate,Purchase Cost
"Drywall Install","$2.50","$1.00"`;

    const items = parseQuickBooksItemCSV(csv);
    expect(items).toHaveLength(1);
    expect(items[0].category).toBe("Finishes");
  });

  it("sets source to quickbooks-import for all items", () => {
    const csv = `Name,Sales Price
"Test Item","$100.00"`;

    const items = parseQuickBooksItemCSV(csv);
    expect(items[0].source).toBe("quickbooks-import");
  });
});
