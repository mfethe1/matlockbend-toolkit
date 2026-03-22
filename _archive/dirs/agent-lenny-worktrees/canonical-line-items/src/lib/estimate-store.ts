/* eslint-disable @typescript-eslint/no-explicit-any */
import { adminDb } from "./db";

// In-memory fallback for edge cases
const memoryStore = new Map<string, any>();

export async function setEstimate(id: string, data: any) {
  const { error } = await adminDb
    .from("estimates")
    .upsert({
      id,
      project_name: data.projectName || "Untitled",
      status: data.status || "review",
      data,
      updated_at: new Date().toISOString(),
    }, { onConflict: "id" });

  if (error) {
    console.error("[EstimateStore] setEstimate error:", error.message);
    memoryStore.set(id, data);
  }
}

export async function getEstimate(id: string) {
  const { data, error } = await adminDb
    .from("estimates")
    .select("data")
    .eq("id", id)
    .single();

  if (error || !data) {
    // Fallback to memory
    return memoryStore.get(id) || null;
  }
  return data.data;
}

export async function listEstimates(limit = 20) {
  const { data, error } = await adminDb
    .from("estimates")
    .select("id, project_name, status, created_at, data")
    .order("created_at", { ascending: false })
    .limit(limit);

  if (error || !data) {
    return Array.from(memoryStore.values()).slice(0, limit);
  }
  return data;
}
