import { NextRequest, NextResponse } from "next/server";
import { generateEstimate } from "@/lib/estimate-engine";
import type { ExtractionResult } from "@/lib/extraction";
import { persistEstimate, cacheEstimateInMemory } from "@/lib/estimate-storage";
import { createClient } from "@/utils/supabase/server";
import { getUsageActorSnapshot, logUsageEvent } from "@/lib/usage-audit";

/**
 * Demo endpoint — keeps GET public for top-of-funnel preview,
 * but requires authentication for server-side demo estimate generation.
 */
export async function GET(request: NextRequest) {
  return NextResponse.json({
    message: "Demo endpoint accepts authenticated POST to generate a new estimate.",
    status: "ready",
    method: request.method,
    signInRequiredForGeneration: true,
  });
}

async function readDemoInput(request: NextRequest): Promise<Record<string, unknown>> {
  const contentType = request.headers.get("content-type") ?? "";
  if (!contentType.toLowerCase().includes("application/json")) {
    return {};
  }

  try {
    const body = await request.json();
    if (body && typeof body === "object" && !Array.isArray(body)) {
      return body as Record<string, unknown>;
    }
  } catch {
    // ignore malformed optional body; route uses static demo data anyway
  }

  return {};
}

export async function POST(request: NextRequest) {
  const rawInput = await readDemoInput(request);
  const supabase = await createClient();
  const {
    data: { user },
    error: authError,
  } = await supabase.auth.getUser();

  if (authError || !user) {
    await logUsageEvent({
      route: "/api/demo",
      eventName: "demo_estimate_blocked_unauthenticated",
      statusCode: 401,
      success: false,
      blocked: true,
      rawInput,
      generatedOutput: {
        error: "Unauthorized — sign in to generate a live demo estimate.",
      },
      metadata: {
        authError: authError?.message ?? null,
      },
    });

    return NextResponse.json(
      { error: "Unauthorized — sign in to generate a live demo estimate." },
      { status: 401 },
    );
  }

  const actor = await getUsageActorSnapshot(user.id, user.email ?? null);

  try {
    const extraction: ExtractionResult = {
      document_type: "blueprint",
      project_name_hint: "Riverside Commons — Commercial Site Work",
      line_items: [
        { description: "4\" Concrete Sidewalk (3000 PSI, broom finish)", quantity: 12600, unit: "SF", unit_price_estimate: 8.5, confidence: 87, source_note: "Sheet C-4", flags: ["SPEC_CONTRADICTION"] },
        { description: "Concrete Curb & Gutter, Type B (6\"x18\")", quantity: 4800, unit: "LF", unit_price_estimate: 32, confidence: 94, source_note: "Sheet C-3", flags: [] },
        { description: "Bulk Earthwork Excavation (medium soil)", quantity: 2400, unit: "CY", unit_price_estimate: 20, confidence: 73, source_note: "Grading plan", flags: [] },
        { description: "Aggregate Base Course, 6\" compacted", quantity: 38500, unit: "SF", unit_price_estimate: 2.55, confidence: 90, source_note: "Paving plan", flags: [] },
        { description: "Asphalt Paving, 3\" base + 2\" surface", quantity: 4278, unit: "SY", unit_price_estimate: 46, confidence: 91, source_note: "Sheet C-5", flags: [] },
        { description: "Storm Drain Pipe, 12\" RCP Class III", quantity: 620, unit: "LF", unit_price_estimate: 52, confidence: 82, source_note: "Sheet C-6", flags: [] },
        { description: "Catch Basin, Precast 2'x2' Curb Inlet", quantity: 8, unit: "EA", unit_price_estimate: 1600, confidence: 95, source_note: "Sheet C-6", flags: [] },
        { description: "Concrete Washout Area (temporary)", quantity: 1, unit: "EA", unit_price_estimate: 300, confidence: 100, source_note: "SWPPP", flags: [] },
        { description: "Erosion Control Silt Fence", quantity: 1200, unit: "LF", unit_price_estimate: 3.5, confidence: 88, source_note: "SWPPP", flags: [] },
        { description: "ADA Curb Ramp w/ Detectable Warning", quantity: 6, unit: "EA", unit_price_estimate: 1750, confidence: 96, source_note: "Sheet C-4", flags: [] },
      ],
      warnings: ["SPEC CONFLICT: Blueprint C-4 specifies 3000 PSI. Section 32 13 13 requires 4000 PSI. Cost impact: ~$6,300 on 12,600 SF."],
      materials_noted: ["concrete", "rebar", "aggregate base", "asphalt", "RCP pipe"],
      overall_dimensions: "Site: 3.2 acres",
      specs: ["3000 PSI concrete (disputed)", "6\" aggregate base compacted to 95% proctor"],
      rooms: [],
    };

    const estimate = generateEstimate(extraction, {
      markup: 28,
      location: "Indianapolis, IN",
    });

    estimate.projectName = "Riverside Commons — Commercial Site Work (Demo)";

    const saved = await persistEstimate(estimate, user.id, {
      projectName: estimate.projectName,
    }).catch((err: unknown) => {
      console.warn("[Demo] Save non-fatal:", err instanceof Error ? err.message : String(err));
      return false;
    });

    if (!saved) {
      cacheEstimateInMemory(estimate);
    }

    await logUsageEvent({
      route: "/api/demo",
      eventName: "demo_estimate_generated",
      statusCode: 200,
      success: true,
      blocked: false,
      estimateId: estimate.id,
      actor,
      rawInput,
      generatedOutput: {
        estimateId: estimate.id,
        projectName: estimate.projectName,
        total: estimate.total,
        lineItemCount: estimate.lineItems?.length ?? 0,
        persisted: saved,
      },
      metadata: {
        location: "Indianapolis, IN",
        markup: 28,
      },
    });

    console.log(`[Demo] Created estimate ${estimate.id}: $${estimate.total?.toLocaleString()}`);

    return NextResponse.json({
      estimateId: estimate.id,
      status: "complete",
    });
  } catch (error) {
    console.error("[Demo] Error:", error);

    await logUsageEvent({
      route: "/api/demo",
      eventName: "demo_estimate_failed",
      statusCode: 500,
      success: false,
      blocked: false,
      actor,
      rawInput,
      generatedOutput: {
        error: error instanceof Error ? error.message : "Failed to create demo estimate",
      },
    });

    return NextResponse.json(
      { error: "Failed to create demo estimate" },
      { status: 500 },
    );
  }
}
