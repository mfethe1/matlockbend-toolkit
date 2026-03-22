/**
 * Estimate Tools — Agent tools for reading and modifying construction estimates
 */

import { adminDb } from "@/lib/db";
import type { AgentTool } from "../runtime";

// ─── Tool Definitions ───

export function createEstimateTools(estimateId?: string): AgentTool[] {
  return [
    {
      name: "get_estimate",
      description:
        "Load a construction estimate by ID. Returns the full estimate with all line items, totals, and project metadata. Use this to understand the current state of an estimate before making changes.",
      input_schema: {
        type: "object" as const,
        properties: {
          estimate_id: {
            type: "string",
            description: "The estimate ID to load. If omitted, uses the current estimate context.",
          },
        },
        required: [],
      },
      creditCost: 0,
      handler: async (input) => {
        const id = (input.estimate_id as string) || estimateId;
        const sandbox = input._sandbox as { userId: string; orgId: string } | undefined;

        if (!id) return { error: "No estimate_id provided and no estimate context set." };
        if (!adminDb) return { error: "Database not configured." };

        const { data, error } = await adminDb
          .from("estimates")
          .select("id, user_id, project_name, data, created_at, updated_at")
          .eq("id", id)
          .single();

        if (error || !data) return { error: "Estimate not found." };

        // Org-scope check
        if (sandbox?.userId && data.user_id !== sandbox.userId) {
          return { error: "Access denied — estimate belongs to a different user." };
        }

        const estimateData = data.data as Record<string, unknown>;
        const lineItems = (estimateData?.lineItems as unknown[]) || [];

        return {
          id: data.id,
          projectName: data.project_name || estimateData?.projectName || "Untitled",
          lineItemCount: lineItems.length,
          lineItems,
          subtotal: estimateData?.subtotal,
          overhead: estimateData?.overhead,
          profit: estimateData?.profit,
          total: estimateData?.total,
          region: estimateData?.region,
          localityMultiplier: estimateData?.localityMultiplier,
          createdAt: data.created_at,
          updatedAt: data.updated_at,
        };
      },
    },

    {
      name: "update_line_item",
      description:
        "Update a specific line item in the current estimate. You can change the cost, quantity, unit, or description. The estimate total will be recalculated automatically.",
      input_schema: {
        type: "object" as const,
        properties: {
          estimate_id: { type: "string", description: "The estimate ID." },
          line_item_description: {
            type: "string",
            description: "The description/name of the line item to update (exact match).",
          },
          new_unit_cost: { type: "number", description: "New unit cost (optional)." },
          new_quantity: { type: "number", description: "New quantity (optional)." },
          new_description: { type: "string", description: "New description text (optional)." },
          reason: { type: "string", description: "Why this change is being made." },
        },
        required: ["line_item_description"],
      },
      creditCost: 1,
      handler: async (input) => {
        const id = (input.estimate_id as string) || estimateId;
        const sandbox = input._sandbox as { userId: string } | undefined;

        if (!id) return { error: "No estimate_id provided." };
        if (!adminDb) return { error: "Database not configured." };

        const { data, error } = await adminDb
          .from("estimates")
          .select("id, user_id, data")
          .eq("id", id)
          .single();

        if (error || !data) return { error: "Estimate not found." };
        if (sandbox?.userId && data.user_id !== sandbox.userId) {
          return { error: "Access denied." };
        }

        const estimateData = data.data as Record<string, unknown>;
        const lineItems = (estimateData?.lineItems as Array<Record<string, unknown>>) || [];

        const targetDesc = input.line_item_description as string;
        const itemIndex = lineItems.findIndex(
          (item) =>
            (item.description as string)?.toLowerCase() === targetDesc.toLowerCase()
        );

        if (itemIndex === -1) {
          // Fuzzy match attempt
          const fuzzyIndex = lineItems.findIndex((item) =>
            (item.description as string)?.toLowerCase().includes(targetDesc.toLowerCase())
          );
          if (fuzzyIndex === -1) {
            return {
              error: `Line item "${targetDesc}" not found.`,
              available_items: lineItems.map((i) => i.description).slice(0, 20),
            };
          }
          // Use fuzzy match
          return await applyUpdate(lineItems, fuzzyIndex, input, id, estimateData);
        }

        return await applyUpdate(lineItems, itemIndex, input, id, estimateData);
      },
    },

    {
      name: "add_line_item",
      description:
        "Add a new line item to the estimate. Provide category, description, quantity, unit, and unit cost.",
      input_schema: {
        type: "object" as const,
        properties: {
          estimate_id: { type: "string", description: "The estimate ID." },
          category: { type: "string", description: "Category (e.g., 'Electrical', 'Plumbing')." },
          description: { type: "string", description: "Line item description." },
          quantity: { type: "number", description: "Quantity." },
          unit: { type: "string", description: "Unit of measure (SF, LF, EA, etc.)." },
          unit_cost: { type: "number", description: "Cost per unit." },
          reason: { type: "string", description: "Why this item is being added." },
        },
        required: ["category", "description", "quantity", "unit", "unit_cost"],
      },
      creditCost: 1,
      handler: async (input) => {
        const id = (input.estimate_id as string) || estimateId;
        const sandbox = input._sandbox as { userId: string } | undefined;

        if (!id) return { error: "No estimate_id provided." };
        if (!adminDb) return { error: "Database not configured." };

        const { data, error } = await adminDb
          .from("estimates")
          .select("id, user_id, data")
          .eq("id", id)
          .single();

        if (error || !data) return { error: "Estimate not found." };
        if (sandbox?.userId && data.user_id !== sandbox.userId) {
          return { error: "Access denied." };
        }

        const estimateData = data.data as Record<string, unknown>;
        const lineItems = (estimateData?.lineItems as Array<Record<string, unknown>>) || [];

        const quantity = input.quantity as number;
        const unitCost = input.unit_cost as number;
        const totalCost = quantity * unitCost;

        const newItem = {
          id: `manual-${Date.now()}`,
          category: input.category as string,
          description: input.description as string,
          quantity,
          unit: input.unit as string,
          unitCost,
          totalCost,
          confidence: 1.0,
          source: "agent",
          addedBy: "buildbid-agent",
          addedAt: new Date().toISOString(),
          reason: input.reason as string || "",
        };

        lineItems.push(newItem);

        // Recalculate totals
        const subtotal = lineItems.reduce((sum, i) => sum + ((i.totalCost as number) || 0), 0);
        const overhead = subtotal * 0.1;
        const profit = subtotal * 0.1;
        const total = subtotal + overhead + profit;

        const updatedData = { ...estimateData, lineItems, subtotal, overhead, profit, total };

        await adminDb
          .from("estimates")
          .update({ data: updatedData, updated_at: new Date().toISOString() })
          .eq("id", id);

        return {
          success: true,
          addedItem: newItem,
          newTotal: total,
          lineItemCount: lineItems.length,
        };
      },
    },

    {
      name: "analyze_scope_gaps",
      description:
        "Analyze the estimate for common missing items based on the project type and existing line items. Returns suggestions for items that may need to be added.",
      input_schema: {
        type: "object" as const,
        properties: {
          estimate_id: { type: "string", description: "The estimate ID to analyze." },
        },
        required: [],
      },
      creditCost: 0,
      handler: async (input) => {
        const id = (input.estimate_id as string) || estimateId;
        const sandbox = input._sandbox as { userId: string } | undefined;

        if (!id) return { error: "No estimate_id provided." };
        if (!adminDb) return { error: "Database not configured." };

        const { data, error } = await adminDb
          .from("estimates")
          .select("id, user_id, data")
          .eq("id", id)
          .single();

        if (error || !data) return { error: "Estimate not found." };
        if (sandbox?.userId && data.user_id !== sandbox.userId) {
          return { error: "Access denied." };
        }

        const estimateData = data.data as Record<string, unknown>;
        const lineItems = (estimateData?.lineItems as Array<Record<string, unknown>>) || [];

        const existingCategories = new Set(
          lineItems.map((i) => (i.category as string)?.toLowerCase())
        );
        const existingDescriptions = lineItems
          .map((i) => (i.description as string)?.toLowerCase())
          .filter(Boolean);

        // Common construction categories that should be present
        const expectedCategories: Record<string, string[]> = {
          general: ["mobilization", "permits", "insurance", "cleanup", "dumpster"],
          sitework: ["excavation", "grading", "erosion control", "site utilities"],
          concrete: ["foundation", "slab", "footings", "rebar"],
          framing: ["wall framing", "roof framing", "trusses", "sheathing"],
          electrical: ["service panel", "wiring", "outlets", "lighting", "fixtures"],
          plumbing: ["rough-in", "fixtures", "water heater", "drain lines"],
          hvac: ["ductwork", "furnace", "air conditioning", "thermostat"],
          insulation: ["wall insulation", "attic insulation", "vapor barrier"],
          drywall: ["hanging", "taping", "finishing", "texture"],
          roofing: ["shingles", "underlayment", "flashing", "gutters"],
          painting: ["interior paint", "exterior paint", "primer", "trim paint"],
          flooring: ["tile", "hardwood", "carpet", "vinyl", "subfloor"],
          exterior: ["siding", "windows", "doors", "trim"],
        };

        const gaps: Array<{ category: string; missing: string[]; severity: string }> = [];

        for (const [category, expected] of Object.entries(expectedCategories)) {
          const missing = expected.filter(
            (item) =>
              !existingDescriptions.some((desc) => desc.includes(item.toLowerCase()))
          );
          if (missing.length > 0 && !existingCategories.has("n/a")) {
            gaps.push({
              category,
              missing,
              severity: missing.length > 2 ? "high" : "medium",
            });
          }
        }

        return {
          totalLineItems: lineItems.length,
          categoriesPresent: [...existingCategories].filter(Boolean),
          gaps: gaps.sort((a, b) => (a.severity === "high" ? -1 : 1)),
          recommendation:
            gaps.length === 0
              ? "Estimate appears comprehensive — no major gaps detected."
              : `Found ${gaps.length} categories with potential missing items. Review the gaps list for items to add.`,
        };
      },
    },
  ];
}

// ─── Helpers ───

async function applyUpdate(
  lineItems: Array<Record<string, unknown>>,
  index: number,
  input: Record<string, unknown>,
  estimateId: string,
  estimateData: Record<string, unknown>
) {
  const item = lineItems[index];
  const oldCost = item.totalCost as number;

  if (input.new_unit_cost !== undefined) item.unitCost = input.new_unit_cost;
  if (input.new_quantity !== undefined) item.quantity = input.new_quantity;
  if (input.new_description !== undefined) item.description = input.new_description;

  item.totalCost = (item.quantity as number) * (item.unitCost as number);
  item.edited = true;
  item.editedBy = "buildbid-agent";
  item.editedAt = new Date().toISOString();
  item.editReason = input.reason || "";

  // Recalculate totals
  const subtotal = lineItems.reduce((sum, i) => sum + ((i.totalCost as number) || 0), 0);
  const overhead = subtotal * 0.1;
  const profit = subtotal * 0.1;
  const total = subtotal + overhead + profit;

  const updatedData = { ...estimateData, lineItems, subtotal, overhead, profit, total };

  await adminDb
    .from("estimates")
    .update({ data: updatedData, updated_at: new Date().toISOString() })
    .eq("id", estimateId);

  return {
    success: true,
    updatedItem: {
      description: item.description,
      oldTotalCost: oldCost,
      newTotalCost: item.totalCost,
      newUnitCost: item.unitCost,
      newQuantity: item.quantity,
    },
    newTotal: total,
  };
}
