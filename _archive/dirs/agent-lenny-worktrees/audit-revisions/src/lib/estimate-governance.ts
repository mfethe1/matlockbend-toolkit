import { adminDb } from "@/lib/db";

type ApprovalRow = {
  estimate_id: string;
  approved_by: string | null;
  approved_at: string | null;
  reason: string | null;
  created_at?: string;
  updated_at?: string;
};

function safeJson(value: unknown): Record<string, unknown> {
  return typeof value === "object" && value !== null ? (value as Record<string, unknown>) : {};
}

export async function getEstimateApproval(estimateId: string): Promise<ApprovalRow | null> {
  if (!adminDb) return null;

  const { data, error } = await adminDb
    .from("estimate_approvals")
    .select("estimate_id, approved_by, approved_at, reason, created_at, updated_at")
    .eq("estimate_id", estimateId)
    .single();

  if (error || !data) return null;
  return data as ApprovalRow;
}

export async function isEstimateApproved(estimateId: string): Promise<boolean> {
  const approval = await getEstimateApproval(estimateId);
  return !!approval?.approved_at;
}

export async function recordEstimateApproval(input: {
  estimateId: string;
  approvedBy: string;
  reason?: string;
}): Promise<{ ok: boolean; error?: string; data?: ApprovalRow }> {
  if (!adminDb) return { ok: false, error: "Database not configured" };

  const payload = {
    estimate_id: input.estimateId,
    approved_by: input.approvedBy,
    approved_at: new Date().toISOString(),
    reason: input.reason?.trim() || null,
    updated_at: new Date().toISOString(),
  };

  const { data, error } = await adminDb
    .from("estimate_approvals")
    .upsert(payload, { onConflict: "estimate_id" })
    .select("estimate_id, approved_by, approved_at, reason, created_at, updated_at")
    .single();

  if (error || !data) {
    return { ok: false, error: error?.message || "Failed to persist approval" };
  }

  return { ok: true, data: data as ApprovalRow };
}

export async function appendEstimateChangeEvent(input: {
  estimateId: string;
  actorUserId: string | null;
  eventType: string;
  details?: Record<string, unknown>;
}): Promise<void> {
  if (!adminDb) return;

  await adminDb.from("estimate_change_events").insert({
    estimate_id: input.estimateId,
    actor_user_id: input.actorUserId,
    event_type: input.eventType,
    details: input.details ?? {},
  });
}

function lineItemsFrom(data: unknown): Array<Record<string, unknown>> {
  const record = safeJson(data);
  const lineItems = record.lineItems || record.line_items;
  return Array.isArray(lineItems) ? lineItems.map((item) => safeJson(item)) : [];
}

function getItemKey(item: Record<string, unknown>, idx: number): string {
  const id = item.id;
  if (typeof id === "string" && id.length > 0) return id;
  return `idx-${idx}`;
}

export function summarizeLineItemDiff(oldData: unknown, newData: unknown): Record<string, number> {
  const oldItems = lineItemsFrom(oldData);
  const newItems = lineItemsFrom(newData);

  const oldMap = new Map<string, Record<string, unknown>>();
  oldItems.forEach((item, idx) => oldMap.set(getItemKey(item, idx), item));

  let added = 0;
  let updated = 0;
  let removed = 0;

  newItems.forEach((item, idx) => {
    const key = getItemKey(item, idx);
    const prior = oldMap.get(key);
    if (!prior) {
      added += 1;
      return;
    }

    oldMap.delete(key);
    if (
      prior.description !== item.description ||
      Number(prior.quantity ?? 0) !== Number(item.quantity ?? 0) ||
      Number(prior.unitCost ?? prior.unit_cost ?? 0) !== Number(item.unitCost ?? item.unit_cost ?? 0) ||
      Number(prior.totalCost ?? prior.total_cost ?? 0) !== Number(item.totalCost ?? item.total_cost ?? 0)
    ) {
      updated += 1;
    }
  });

  removed = oldMap.size;

  return { added, updated, removed, total: added + updated + removed };
}

export function summarizeMarkupDiff(oldData: unknown, newData: unknown): Record<string, unknown> | null {
  const oldMarkup = safeJson(safeJson(oldData).markupConfig);
  const newMarkup = safeJson(safeJson(newData).markupConfig);

  const keys = ["overhead", "profit", "bond_insurance", "contingency", "mobilization", "distributeEvenly"];
  const changed: Record<string, { from: unknown; to: unknown }> = {};

  for (const key of keys) {
    if (oldMarkup[key] !== newMarkup[key]) {
      changed[key] = { from: oldMarkup[key] ?? null, to: newMarkup[key] ?? null };
    }
  }

  return Object.keys(changed).length > 0 ? changed : null;
}

export async function listEstimateChangeEvents(estimateId: string, limit = 50): Promise<Array<Record<string, unknown>>> {
  if (!adminDb) return [];

  const { data, error } = await adminDb
    .from("estimate_change_events")
    .select("id, estimate_id, actor_user_id, event_type, details, created_at")
    .eq("estimate_id", estimateId)
    .order("created_at", { ascending: false })
    .limit(limit);

  if (error || !data) return [];
  return data as Array<Record<string, unknown>>;
}
