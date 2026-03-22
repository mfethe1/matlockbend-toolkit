import { randomUUID } from "crypto";
import { adminDb } from "@/lib/db";

export const ONBOARDING_SAMPLE_PROJECT_NAME = "Getting Started Example";
export const ONBOARDING_SAMPLE_DESCRIPTION =
  "Walkthrough: review the scope, adjust one line item, then export your proposal. Delete this project when you're ready to start real work.";

function isOnboardingSample(row: { project_name?: string | null; data?: Record<string, unknown> | null }) {
  const meta = (row.data?.meta as Record<string, unknown> | undefined) ?? {};
  return meta.isOnboardingSample === true || row.project_name === ONBOARDING_SAMPLE_PROJECT_NAME;
}

function buildSampleEstimateData() {
  const lineItems = [
    {
      id: "sample-li-1",
      category: "General Conditions",
      description: "Mobilization + permits",
      quantity: 1,
      unit: "LS",
      unitCost: 1850,
      totalCost: 1850,
      confidence: 0.98,
      source: "manual",
    },
    {
      id: "sample-li-2",
      category: "Sitework",
      description: "Selective demo and debris haul-off",
      quantity: 1,
      unit: "LS",
      unitCost: 2400,
      totalCost: 2400,
      confidence: 0.96,
      source: "manual",
    },
    {
      id: "sample-li-3",
      category: "Concrete",
      description: "4\" slab patch + finish (250 SF)",
      quantity: 250,
      unit: "SF",
      unitCost: 14,
      totalCost: 3500,
      confidence: 0.95,
      source: "manual",
    },
  ];

  const subtotal = lineItems.reduce((sum, item) => sum + item.totalCost, 0);
  const markup = 20;
  const total = Math.round((subtotal * (1 + markup / 100)) * 100) / 100;

  return {
    projectName: ONBOARDING_SAMPLE_PROJECT_NAME,
    status: "review",
    createdAt: new Date().toISOString(),
    rooms: [],
    lineItems,
    subtotal,
    markup,
    total,
    confidence: 0.95,
    lowRange: Math.round(total * 0.9),
    highRange: Math.round(total * 1.1),
    blueprintUrl: "",
    onboardingDescription: ONBOARDING_SAMPLE_DESCRIPTION,
    meta: {
      isOnboardingSample: true,
      onboardingVersion: 1,
    },
  };
}

export async function ensureUserOnboardingSample(userId: string): Promise<void> {
  if (!adminDb || !userId) return;

  const { data: estimates, error: listError } = await adminDb
    .from("estimates")
    .select("id, project_name, data, created_at")
    .eq("user_id", userId)
    .order("created_at", { ascending: true })
    .limit(200);

  if (listError) {
    console.error("[onboarding] failed to inspect user estimates", listError.message);
    return;
  }

  const rows = estimates ?? [];
  const sampleRows = rows.filter(isOnboardingSample);

  if (sampleRows.length > 1) {
    const [, ...duplicates] = sampleRows;
    const duplicateIds = duplicates.map((row) => row.id);
    if (duplicateIds.length > 0) {
      await adminDb.from("estimates").delete().in("id", duplicateIds);
    }
  }

  if (rows.length > 0) {
    return;
  }

  const sampleData = buildSampleEstimateData();
  const { error: insertError } = await adminDb.from("estimates").insert({
    id: randomUUID(),
    user_id: userId,
    project_name: ONBOARDING_SAMPLE_PROJECT_NAME,
    status: "review",
    data: sampleData,
  });

  if (insertError && insertError.code !== "23505") {
    console.error("[onboarding] failed to insert onboarding sample", insertError.message);
  }
}
