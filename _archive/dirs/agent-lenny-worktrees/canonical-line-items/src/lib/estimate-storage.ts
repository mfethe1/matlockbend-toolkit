import { estimatesStore } from "@/lib/estimates-store";
import { adminDb, saveEstimate } from "@/lib/db";
import type { Estimate } from "@/types/estimate";

type EstimateDbRow = {
  id: string;
  user_id: string | null;
  project_name: string | null;
  status: "processing" | "review" | "finalized" | string | null;
  blueprint_url: string | null;
  data: unknown;
  created_at: string | null;
  updated_at: string | null;
};

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function normalizeStatus(status: unknown): "processing" | "review" | "finalized" {
  if (status === "processing" || status === "review" || status === "finalized") {
    return status;
  }
  return "processing";
}

function toEstimate(row: EstimateDbRow, fallback: Estimate | null = null): Estimate {
  const persistedData = isRecord(row.data) ? (row.data as Record<string, unknown>) : {};
  const fromDbName = row.project_name || (persistedData.projectName as string);

  // Handle both snake_case (Supabase JSONB) and camelCase (in-memory) field names
  const lineItems = (persistedData.lineItems || persistedData.line_items || fallback?.lineItems || []) as Estimate["lineItems"];
  // rooms_objects might be a summary string like "31 rooms / 4 objects" — only use if it's an array
  const rawRooms = persistedData.rooms || (Array.isArray(persistedData.rooms_objects) ? persistedData.rooms_objects : null) || fallback?.rooms || [];
  const rooms = (Array.isArray(rawRooms) ? rawRooms : []) as Estimate["rooms"];
  const subtotalVal = Number(persistedData.subtotal ?? persistedData.total_cost ?? 0);
  const totalVal = Number(persistedData.total ?? persistedData.sell_price ?? persistedData.total_cost ?? 0);
  // If subtotal is still 0 but we have line items, compute from items
  const computedSubtotal = subtotalVal > 0 ? subtotalVal : lineItems.reduce((s: number, i: any) => s + (i.totalCost || i.total_cost || 0), 0);

  return {
    id: row.id,
    projectName: fromDbName || (persistedData.projectName as string) || "Untitled Project",
    createdAt: (persistedData.createdAt as string) || row.created_at || new Date().toISOString(),
    status: normalizeStatus(row.status || persistedData.status),
    rooms,
    lineItems,
    subtotal: computedSubtotal,
    markup: Number(persistedData.markup ?? 0),
    total: totalVal > 0 ? totalVal : computedSubtotal,
    confidence: Number(persistedData.confidence ?? 0),
    lowRange: Number(persistedData.lowRange ?? 0),
    highRange: Number(persistedData.highRange ?? 0),
    blueprintUrl: row.blueprint_url || (persistedData.blueprintUrl as string) || "",
    totalCost: Number(persistedData.totalCost ?? persistedData.total_cost ?? 0),
    nicExclusions: (persistedData.nicExclusions as Estimate["nicExclusions"]),
    conflictCount: (persistedData.conflictCount as number),
    markupConfig: (persistedData.markupConfig as Estimate["markupConfig"]),
  };
}

export function mapEstimateRecord(row: unknown): Estimate | null {
  if (!isRecord(row)) return null;

  const dbRow = row as EstimateDbRow;
  if (typeof dbRow.id !== "string") return null;

  return toEstimate(dbRow);
}

export async function getPersistedEstimate(id: string): Promise<Estimate | null> {
  if (adminDb) {
    const { data, error } = await adminDb
      .from("estimates")
      .select("id, user_id, project_name, status, blueprint_url, data, created_at, updated_at")
      .eq("id", id)
      .single();

    if (!error && data) {
      return mapEstimateRecord(data);
    }
  }

  const fallback = estimatesStore.get(id);
  return fallback ? { ...fallback } : null;
}

export async function persistEstimate(
  estimate: Estimate,
  userId?: string | null,
  options?: {
    projectName?: string;
    rawPrompt?: string | null;
  }
): Promise<boolean> {
  let dbSaved = false;

  try {
    dbSaved = await saveEstimate(
      {
        id: estimate.id,
        userId: userId ?? null,
        projectName: options?.projectName || estimate.projectName,
        rawPrompt: options?.rawPrompt,
        data: estimate as unknown as Record<string, unknown>,
      }
    );
  } catch {
    dbSaved = false;
  }

  if (dbSaved || !adminDb) {
    estimatesStore.set(estimate.id, estimate);
  }

  return dbSaved || !adminDb;
}

export function cacheEstimateInMemory(estimate: Estimate): void {
  estimatesStore.set(estimate.id, estimate);
}
