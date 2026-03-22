import { estimatesStore } from "@/lib/estimates-store";
import { adminDb } from "@/lib/db";
import type { Estimate } from "@/types/estimate";

type EstimateDbRow = {
  id: string;
  user_id: string | null;
  project_name: string | null;
  status: "processing" | "review" | "finalized" | string | null;
  blueprint_url: string | null;
  data: unknown;
  revision?: number | null;
  created_at: string | null;
  updated_at: string | null;
};

export type PersistEstimateOptions = {
  projectName?: string;
  rawPrompt?: string | null;
  expectedRevision?: number | null;
};

export type PersistEstimateResult = {
  ok: boolean;
  conflict: boolean;
  durable: boolean;
  revision: number;
  currentRevision?: number;
  storage: "database" | "memory";
  error?: string;
};

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function cloneEstimate(estimate: Estimate): Estimate {
  return JSON.parse(JSON.stringify(estimate)) as Estimate;
}

function normalizeStatus(status: unknown): "processing" | "review" | "finalized" {
  if (status === "processing" || status === "review" || status === "finalized") {
    return status;
  }
  return "processing";
}

function getRevisionFromUnknown(value: unknown, fallback = 0): number {
  const parsed = Number(value);
  if (!Number.isFinite(parsed) || parsed < 0) return fallback;
  return Math.floor(parsed);
}

function toEstimate(row: EstimateDbRow, fallback: Estimate | null = null): Estimate {
  const persistedData = isRecord(row.data) ? (row.data as Record<string, unknown>) : {};
  const fromDbName = row.project_name || (persistedData.projectName as string);

  const lineItems = (persistedData.lineItems || persistedData.line_items || fallback?.lineItems || []) as Estimate["lineItems"];
  const rawRooms =
    persistedData.rooms ||
    (Array.isArray(persistedData.rooms_objects) ? persistedData.rooms_objects : null) ||
    fallback?.rooms ||
    [];
  const rooms = (Array.isArray(rawRooms) ? rawRooms : []) as Estimate["rooms"];
  const subtotalVal = Number(persistedData.subtotal ?? persistedData.total_cost ?? 0);
  const totalVal = Number(persistedData.total ?? persistedData.sell_price ?? persistedData.total_cost ?? 0);
  const computedSubtotal =
    subtotalVal > 0 ? subtotalVal : lineItems.reduce((s: number, i: any) => s + (i.totalCost || i.total_cost || 0), 0);

  const revision = getRevisionFromUnknown(
    row.revision ?? persistedData.revision,
    getRevisionFromUnknown(fallback?.revision, 0)
  );

  return {
    id: row.id,
    projectName: fromDbName || (persistedData.projectName as string) || "Untitled Project",
    createdAt: (persistedData.createdAt as string) || row.created_at || new Date().toISOString(),
    updatedAt: row.updated_at || (persistedData.updatedAt as string) || undefined,
    revision,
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
    nicExclusions: persistedData.nicExclusions as Estimate["nicExclusions"],
    conflictCount: persistedData.conflictCount as number,
    markupConfig: persistedData.markupConfig as Estimate["markupConfig"],
  };
}

function currentMemoryRevision(id: string): number {
  return getRevisionFromUnknown(estimatesStore.get(id)?.revision, 0);
}

function updateMemoryEstimate(estimate: Estimate, revision: number): Estimate {
  const next: Estimate = {
    ...cloneEstimate(estimate),
    revision,
    updatedAt: new Date().toISOString(),
  };
  estimatesStore.set(estimate.id, next);
  return next;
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
      .select("id, user_id, project_name, status, blueprint_url, data, revision, created_at, updated_at")
      .eq("id", id)
      .single();

    if (!error && data) {
      return mapEstimateRecord(data);
    }
  }

  const fallback = estimatesStore.get(id);
  return fallback ? cloneEstimate(fallback) : null;
}

export async function persistEstimateRevisioned(
  estimate: Estimate,
  userId?: string | null,
  options?: PersistEstimateOptions
): Promise<PersistEstimateResult> {
  const providedExpected = options?.expectedRevision;
  const expectedRevision =
    typeof providedExpected === "number"
      ? Math.max(0, Math.floor(providedExpected))
      : providedExpected === null
        ? null
        : undefined;

  if (!adminDb) {
    const currentRevision = currentMemoryRevision(estimate.id);

    if (
      expectedRevision !== undefined &&
      expectedRevision !== null &&
      currentRevision !== expectedRevision
    ) {
      return {
        ok: false,
        conflict: true,
        durable: false,
        revision: currentRevision,
        currentRevision,
        storage: "memory",
        error: "Revision conflict (memory fallback)",
      };
    }

    const baseRevision =
      expectedRevision ?? getRevisionFromUnknown(estimate.revision, currentRevision);
    const nextRevision = baseRevision + 1;
    updateMemoryEstimate(estimate, nextRevision);

    return {
      ok: true,
      conflict: false,
      durable: false,
      revision: nextRevision,
      storage: "memory",
    };
  }

  const nowIso = new Date().toISOString();

  const payloadData = {
    ...(estimate as unknown as Record<string, unknown>),
    updatedAt: nowIso,
  };

  if (expectedRevision !== undefined && expectedRevision !== null) {
    const nextRevision = expectedRevision + 1;

    const updatePayload: Record<string, unknown> = {
      project_name: options?.projectName || estimate.projectName,
      raw_prompt: options?.rawPrompt,
      data: {
        ...payloadData,
        revision: nextRevision,
      },
      revision: nextRevision,
      updated_at: nowIso,
    };

    if (userId) {
      updatePayload.user_id = userId;
    }

    let query = adminDb
      .from("estimates")
      .update(updatePayload)
      .eq("id", estimate.id)
      .eq("revision", expectedRevision);

    if (userId) {
      query = query.eq("user_id", userId);
    }

    const { data, error } = await query
      .select("id, revision")
      .maybeSingle();

    if (error) {
      const currentRevision = await getCurrentRevisionFromDb(estimate.id);
      return {
        ok: false,
        conflict: false,
        durable: true,
        revision: currentRevision ?? expectedRevision,
        currentRevision: currentRevision ?? undefined,
        storage: "database",
        error: error.message,
      };
    }

    if (!data) {
      const currentRevision = await getCurrentRevisionFromDb(estimate.id);
      return {
        ok: false,
        conflict: true,
        durable: true,
        revision: currentRevision ?? expectedRevision,
        currentRevision: currentRevision ?? undefined,
        storage: "database",
        error: "Revision conflict",
      };
    }

    const persistedRevision = getRevisionFromUnknown(data.revision, nextRevision);
    updateMemoryEstimate(estimate, persistedRevision);

    return {
      ok: true,
      conflict: false,
      durable: true,
      revision: persistedRevision,
      storage: "database",
    };
  }

  const currentRevision =
    (await getCurrentRevisionFromDb(estimate.id)) ??
    getRevisionFromUnknown(estimate.revision, 0);
  const nextRevision = currentRevision + 1;

  const { error } = await adminDb.from("estimates").upsert({
    id: estimate.id,
    user_id: userId ?? null,
    project_name: options?.projectName || estimate.projectName,
    raw_prompt: options?.rawPrompt,
    data: {
      ...payloadData,
      revision: nextRevision,
    },
    revision: nextRevision,
    updated_at: nowIso,
  });

  if (error) {
    return {
      ok: false,
      conflict: false,
      durable: true,
      revision: currentRevision,
      currentRevision,
      storage: "database",
      error: error.message,
    };
  }

  updateMemoryEstimate(estimate, nextRevision);

  return {
    ok: true,
    conflict: false,
    durable: true,
    revision: nextRevision,
    storage: "database",
  };
}

async function getCurrentRevisionFromDb(estimateId: string): Promise<number | null> {
  if (!adminDb) return null;

  const { data, error } = await adminDb
    .from("estimates")
    .select("revision")
    .eq("id", estimateId)
    .maybeSingle();

  if (error || !data) return null;
  return getRevisionFromUnknown((data as { revision?: number | null }).revision, 0);
}

export async function persistEstimate(
  estimate: Estimate,
  userId?: string | null,
  options?: PersistEstimateOptions
): Promise<boolean> {
  const result = await persistEstimateRevisioned(estimate, userId, options);
  return result.ok;
}

export function cacheEstimateInMemory(estimate: Estimate): void {
  const revision = getRevisionFromUnknown(estimate.revision, currentMemoryRevision(estimate.id));
  updateMemoryEstimate(estimate, revision);
}
