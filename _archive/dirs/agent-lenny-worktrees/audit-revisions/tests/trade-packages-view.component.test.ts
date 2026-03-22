import { describe, expect, it, vi } from "vitest";
import type { TradePackage } from "@/lib/trade-partitioning";
import { createInviteSubsClickHandler } from "@/components/trade-packages-view";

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

describe("TradePackagesView invite action wiring", () => {
  it("stops card toggle click bubbling and triggers invite action", () => {
    const onInviteCreated = vi.fn();
    const stopPropagation = vi.fn();

    const clickHandler = createInviteSubsClickHandler({
      pkg: mockPackage,
      onInviteCreated,
    });

    const result = clickHandler({ stopPropagation } as unknown as any);

    expect(stopPropagation).toHaveBeenCalledTimes(1);
    expect(onInviteCreated).toHaveBeenCalledTimes(1);
    expect(result.payload.tradePackage.divisionCode).toBe("03");
    expect(result.payload.outreach.responded.at).toBeNull();
  });
});
