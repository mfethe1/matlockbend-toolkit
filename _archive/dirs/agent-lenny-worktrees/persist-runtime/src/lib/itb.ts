import crypto from "node:crypto";
import type { LineItem } from "@/types/estimate";
import { partitionByTrade } from "@/lib/trade-partitioning";

export type ScopedTradeSnapshot = {
  estimateId: string;
  projectName: string;
  divisionCode: string;
  divisionName: string;
  tradeLabel: string;
  lineItems: LineItem[];
  subtotal: number;
  itemCount: number;
};

export function toLineItems(raw: unknown): LineItem[] {
  if (!Array.isArray(raw)) return [];
  return raw.filter((item): item is LineItem => {
    if (!item || typeof item !== "object") return false;
    const candidate = item as Partial<LineItem>;
    return (
      typeof candidate.id === "string" &&
      typeof candidate.description === "string" &&
      typeof candidate.quantity === "number" &&
      typeof candidate.unit === "string" &&
      typeof candidate.totalCost === "number" &&
      typeof candidate.unitCost === "number" &&
      typeof candidate.category === "string" &&
      typeof candidate.confidence === "number" &&
      typeof candidate.source === "string"
    );
  });
}

export function buildTradeSnapshot(params: {
  estimateId: string;
  projectName?: string | null;
  divisionCode: string;
  lineItems: LineItem[];
}): ScopedTradeSnapshot | null {
  const partition = partitionByTrade(params.lineItems);
  const pkg = partition.packages.find((p) => p.divisionCode === params.divisionCode);
  if (!pkg) return null;

  return {
    estimateId: params.estimateId,
    projectName: params.projectName || "Untitled Project",
    divisionCode: pkg.divisionCode,
    divisionName: pkg.divisionName,
    tradeLabel: pkg.tradeLabel,
    lineItems: pkg.lineItems,
    subtotal: pkg.subtotal,
    itemCount: pkg.itemCount,
  };
}

export function newInviteToken() {
  return crypto.randomBytes(18).toString("base64url");
}
