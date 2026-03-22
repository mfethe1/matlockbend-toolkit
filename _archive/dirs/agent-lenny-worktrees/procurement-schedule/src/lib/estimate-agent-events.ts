import { adminDb } from "@/lib/db";

export type EstimateAgentEventInput = {
  estimateId: string;
  actorUserId?: string | null;
  source: string;
  eventType: string;
  expectedRevision?: number | null;
  resultingRevision?: number | null;
  toolCalls?: unknown;
  mutationSummary?: unknown;
  metadata?: unknown;
};

export type EstimateAgentEventRecord = {
  id: string;
  estimate_id: string;
  actor_user_id: string | null;
  source: string;
  event_type: string;
  expected_revision: number | null;
  resulting_revision: number | null;
  tool_calls: unknown;
  mutation_summary: unknown;
  metadata: unknown;
  created_at: string;
  _memory_seq?: number;
};

const memoryLedger = new Map<string, EstimateAgentEventRecord[]>();
let memorySequence = 0;

function toIntOrNull(value: unknown): number | null {
  if (typeof value !== "number" || !Number.isFinite(value)) return null;
  return Math.floor(value);
}

function normalizeActorUserId(value: string | null | undefined): string | null {
  if (!value) return null;
  const trimmed = value.trim();
  const uuidV4 = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
  return uuidV4.test(trimmed) ? trimmed : null;
}

function buildRecord(input: EstimateAgentEventInput): EstimateAgentEventRecord {
  return {
    id: crypto.randomUUID(),
    estimate_id: input.estimateId,
    actor_user_id: normalizeActorUserId(input.actorUserId),
    source: input.source,
    event_type: input.eventType,
    expected_revision: toIntOrNull(input.expectedRevision),
    resulting_revision: toIntOrNull(input.resultingRevision),
    tool_calls: input.toolCalls ?? null,
    mutation_summary: input.mutationSummary ?? null,
    metadata: input.metadata ?? null,
    created_at: new Date().toISOString(),
    _memory_seq: ++memorySequence,
  };
}

function appendToMemory(record: EstimateAgentEventRecord): void {
  const existing = memoryLedger.get(record.estimate_id) || [];
  existing.push(record);
  memoryLedger.set(record.estimate_id, existing);
}

export async function appendEstimateAgentEvent(input: EstimateAgentEventInput): Promise<{ ok: boolean; durable: boolean; event: EstimateAgentEventRecord }> {
  const record = buildRecord(input);

  if (adminDb) {
    const { error } = await adminDb.from("estimate_agent_events").insert({
      estimate_id: record.estimate_id,
      actor_user_id: record.actor_user_id,
      source: record.source,
      event_type: record.event_type,
      expected_revision: record.expected_revision,
      resulting_revision: record.resulting_revision,
      tool_calls: record.tool_calls,
      mutation_summary: record.mutation_summary,
      metadata: record.metadata,
      created_at: record.created_at,
    });

    if (!error) {
      return { ok: true, durable: true, event: record };
    }
  }

  appendToMemory(record);
  return { ok: true, durable: false, event: record };
}

export async function listEstimateAgentEvents(estimateId: string, limit = 100): Promise<EstimateAgentEventRecord[]> {
  if (adminDb) {
    const { data, error } = await adminDb
      .from("estimate_agent_events")
      .select("id, estimate_id, actor_user_id, source, event_type, expected_revision, resulting_revision, tool_calls, mutation_summary, metadata, created_at")
      .eq("estimate_id", estimateId)
      .order("created_at", { ascending: false })
      .limit(limit);

    if (!error && Array.isArray(data)) {
      return data as EstimateAgentEventRecord[];
    }
  }

  const records = [...(memoryLedger.get(estimateId) || [])]
    .sort((a, b) => {
      const byCreatedAt = b.created_at.localeCompare(a.created_at);
      if (byCreatedAt !== 0) return byCreatedAt;
      return (b._memory_seq ?? 0) - (a._memory_seq ?? 0);
    });
  return records.slice(0, Math.max(0, limit));
}

export function resetEstimateAgentEventsForTests(): void {
  memoryLedger.clear();
  memorySequence = 0;
}
