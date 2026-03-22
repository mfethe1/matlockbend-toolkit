import { describe, expect, it } from "vitest";
import type { TradePackage } from "@/lib/trade-partitioning";
import { createInvitePayload, isInvitePayload } from "@/lib/trade-package-invites";

const mockPackage: TradePackage = {
  divisionCode: "03",
  divisionName: "Concrete",
  tradeLabel: "Concrete Contractor",
  icon: "🧱",
  color: "#999",
  subtotal: 125000,
  itemCount: 2,
  typicalSubs: ["Flatwork", "Concrete Paving"],
  lineItems: [
    {
      id: "li-1",
      category: "Concrete",
      description: "Sidewalk",
      quantity: 100,
      unit: "sf",
      unitCost: 12,
      totalCost: 1200,
      confidence: 0.95,
      source: "manual",
    },
  ],
};

describe("Invite payload contract", () => {
  it("creates payload with trade package + sub filters + outreach placeholders", () => {
    const payload = createInvitePayload(mockPackage, { region: "Indianapolis, IN" });

    expect(payload.tradePackage).toEqual({
      divisionCode: "03",
      divisionName: "Concrete",
      tradeLabel: "Concrete Contractor",
      subtotal: 125000,
      itemCount: 2,
    });

    expect(payload.subFilters).toEqual({
      divisionCode: "03",
      region: "Indianapolis, IN",
      typicalSubs: ["Flatwork", "Concrete Paving"],
    });

    expect(payload.outreach).toEqual({
      sent: { at: null },
      opened: { at: null },
      responded: { at: null },
    });
    expect(isInvitePayload(payload)).toBe(true);
  });

  it("rejects malformed payloads", () => {
    expect(isInvitePayload({ foo: "bar" })).toBe(false);
    expect(
      isInvitePayload({
        tradePackage: { divisionCode: "03" },
        subFilters: { divisionCode: "03", typicalSubs: [] },
      }),
    ).toBe(false);
  });
});
