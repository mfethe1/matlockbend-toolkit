/**
 * Change Order Detector — AI-powered CO generation
 * 
 * This replaces Procore's manual change order workflow.
 * Detects scope changes between estimate versions or document revisions,
 * quantifies the cost impact, and generates a professional CO document.
 * 
 * This is a KEY DIFFERENTIATOR: Procore requires manual CO creation.
 * We detect changes automatically and draft the CO for review.
 */

import type { LineItem } from "@/types/estimate";

export interface ChangeOrder {
  id: string;
  estimateId: string;
  type: "addition" | "deletion" | "modification" | "condition_change";
  status: "draft" | "pending_review" | "approved" | "rejected";
  description: string;
  reason: string;
  lineItems: ChangeOrderLineItem[];
  originalTotal: number;
  newTotal: number;
  netChange: number;
  createdAt: string;
  createdBy: "agent" | "user";
  confidence: number;
}

export interface ChangeOrderLineItem {
  description: string;
  originalQty: number;
  newQty: number;
  originalUnitCost: number;
  newUnitCost: number;
  unit: string;
  originalTotal: number;
  newTotal: number;
  change: number;
  changeType: "added" | "removed" | "increased" | "decreased" | "repriced";
}

/**
 * Compare two versions of an estimate and generate change orders.
 * This is the core differentiator — Procore can't do this.
 */
export function detectChanges(
  original: LineItem[],
  revised: LineItem[],
  estimateId: string
): ChangeOrder[] {
  const changes: ChangeOrder[] = [];
  const originalMap = new Map(original.map((i) => [i.id, i]));
  const revisedMap = new Map(revised.map((i) => [i.id, i]));

  // Detect additions
  const addedItems: ChangeOrderLineItem[] = [];
  for (const item of revised) {
    if (!originalMap.has(item.id)) {
      addedItems.push({
        description: item.description,
        originalQty: 0,
        newQty: item.quantity,
        originalUnitCost: 0,
        newUnitCost: item.unitCost,
        unit: item.unit,
        originalTotal: 0,
        newTotal: item.totalCost,
        change: item.totalCost,
        changeType: "added",
      });
    }
  }

  if (addedItems.length > 0) {
    const netChange = addedItems.reduce((s, i) => s + i.change, 0);
    changes.push({
      id: `co-add-${Date.now()}`,
      estimateId,
      type: "addition",
      status: "draft",
      description: `${addedItems.length} new scope item(s) added`,
      reason: "Scope addition detected from revised documents",
      lineItems: addedItems,
      originalTotal: 0,
      newTotal: netChange,
      netChange,
      createdAt: new Date().toISOString(),
      createdBy: "agent",
      confidence: 0.85,
    });
  }

  // Detect deletions
  const removedItems: ChangeOrderLineItem[] = [];
  for (const item of original) {
    if (!revisedMap.has(item.id)) {
      removedItems.push({
        description: item.description,
        originalQty: item.quantity,
        newQty: 0,
        originalUnitCost: item.unitCost,
        newUnitCost: 0,
        unit: item.unit,
        originalTotal: item.totalCost,
        newTotal: 0,
        change: -item.totalCost,
        changeType: "removed",
      });
    }
  }

  if (removedItems.length > 0) {
    const netChange = removedItems.reduce((s, i) => s + i.change, 0);
    changes.push({
      id: `co-del-${Date.now()}`,
      estimateId,
      type: "deletion",
      status: "draft",
      description: `${removedItems.length} scope item(s) removed`,
      reason: "Scope reduction detected from revised documents",
      lineItems: removedItems,
      originalTotal: -netChange,
      newTotal: 0,
      netChange,
      createdAt: new Date().toISOString(),
      createdBy: "agent",
      confidence: 0.85,
    });
  }

  // Detect modifications (qty or cost changes)
  const modifiedItems: ChangeOrderLineItem[] = [];
  for (const item of revised) {
    const orig = originalMap.get(item.id);
    if (!orig) continue;

    const qtyChanged = item.quantity !== orig.quantity;
    const costChanged = Math.abs(item.unitCost - orig.unitCost) > 0.01;

    if (qtyChanged || costChanged) {
      let changeType: ChangeOrderLineItem["changeType"] = "repriced";
      if (qtyChanged && item.quantity > orig.quantity) changeType = "increased";
      else if (qtyChanged && item.quantity < orig.quantity) changeType = "decreased";

      modifiedItems.push({
        description: item.description,
        originalQty: orig.quantity,
        newQty: item.quantity,
        originalUnitCost: orig.unitCost,
        newUnitCost: item.unitCost,
        unit: item.unit,
        originalTotal: orig.totalCost,
        newTotal: item.totalCost,
        change: item.totalCost - orig.totalCost,
        changeType,
      });
    }
  }

  if (modifiedItems.length > 0) {
    const netChange = modifiedItems.reduce((s, i) => s + i.change, 0);
    const origTotal = modifiedItems.reduce((s, i) => s + i.originalTotal, 0);
    const newTotal = modifiedItems.reduce((s, i) => s + i.newTotal, 0);

    changes.push({
      id: `co-mod-${Date.now()}`,
      estimateId,
      type: "modification",
      status: "draft",
      description: `${modifiedItems.length} line item(s) modified`,
      reason: "Quantity or pricing changes detected",
      lineItems: modifiedItems,
      originalTotal: origTotal,
      newTotal,
      netChange,
      createdAt: new Date().toISOString(),
      createdBy: "agent",
      confidence: 0.9,
    });
  }

  return changes;
}

/**
 * Format a change order for display or export.
 */
export function formatChangeOrder(co: ChangeOrder): string {
  const lines = [
    `═══════════════════════════════════════════════`,
    `CHANGE ORDER: ${co.id}`,
    `Type: ${co.type.toUpperCase()} | Status: ${co.status.toUpperCase()}`,
    `═══════════════════════════════════════════════`,
    ``,
    `Description: ${co.description}`,
    `Reason: ${co.reason}`,
    `Confidence: ${Math.round(co.confidence * 100)}%`,
    ``,
    `LINE ITEMS:`,
    `${"─".repeat(80)}`,
    `${"Description".padEnd(35)} ${"Change".padEnd(12)} ${"Original".padEnd(12)} ${"New".padEnd(12)} ${"Diff".padEnd(12)}`,
    `${"─".repeat(80)}`,
  ];

  for (const item of co.lineItems) {
    const changeLabel = item.changeType.toUpperCase();
    lines.push(
      `${item.description.slice(0, 34).padEnd(35)} ${changeLabel.padEnd(12)} $${item.originalTotal.toLocaleString().padEnd(11)} $${item.newTotal.toLocaleString().padEnd(11)} ${item.change >= 0 ? "+" : ""}$${item.change.toLocaleString()}`
    );
  }

  lines.push(`${"─".repeat(80)}`);
  lines.push(
    `${"TOTAL".padEnd(35)} ${"".padEnd(12)} $${co.originalTotal.toLocaleString().padEnd(11)} $${co.newTotal.toLocaleString().padEnd(11)} ${co.netChange >= 0 ? "+" : ""}$${co.netChange.toLocaleString()}`
  );
  lines.push(``);

  return lines.join("\n");
}
