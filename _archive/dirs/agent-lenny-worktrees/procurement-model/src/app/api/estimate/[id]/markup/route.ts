import { NextRequest, NextResponse } from "next/server";
import { adminDb } from "@/lib/db";
import { requireEstimateAccess } from "@/lib/auth-utils";
import { appendEstimateChangeEvent } from "@/lib/estimate-governance";

interface RouteParams {
  params: Promise<{ id: string }>;
}

// Save markup configuration for an estimate
export async function PATCH(request: NextRequest, { params }: RouteParams) {
  const { id } = await params;
  
  const shareToken = request.headers.get("x-share-token")?.trim();
  const authCheck = await requireEstimateAccess(id, shareToken);

  if (!authCheck.authorized) {
    return NextResponse.json(
      { error: authCheck.error },
      { status: authCheck.status || 401 }
    );
  }

  try {
    const body = await request.json();
    const { markupConfig } = body;

    if (!markupConfig) {
      return NextResponse.json({ error: "Missing markupConfig" }, { status: 400 });
    }

    // Validate markup fields
    const fields = ["overhead", "profit", "bond_insurance", "contingency", "mobilization"];
    for (const field of fields) {
      if (typeof markupConfig[field] !== "number" || markupConfig[field] < 0 || markupConfig[field] > 100) {
        return NextResponse.json({ error: `Invalid ${field}: must be 0-100` }, { status: 400 });
      }
    }

    if (!adminDb) {
      return NextResponse.json({ error: "Database not available" }, { status: 503 });
    }

    const existing = authCheck.data;
    if (!existing) {
      return NextResponse.json({ error: "Estimate not found" }, { status: 404 });
    }

    // Parse existing data
    let estData = existing.data;
    if (typeof estData === "string") {
      estData = JSON.parse(estData);
    }

    // Merge markup config into data
    const updatedData = {
      ...estData,
      markupConfig: {
        overhead: markupConfig.overhead,
        profit: markupConfig.profit,
        bond_insurance: markupConfig.bond_insurance,
        contingency: markupConfig.contingency,
        mobilization: markupConfig.mobilization,
        distributeEvenly: markupConfig.distributeEvenly ?? false,
      },
    };

    // Recalculate total with new markup
    const totalMarkupPct = markupConfig.overhead + markupConfig.profit + markupConfig.bond_insurance + markupConfig.contingency + markupConfig.mobilization;
    const subtotal = updatedData.total_cost || updatedData.subtotal || 0;
    updatedData.markup_total = Math.round(subtotal * (totalMarkupPct / 100));
    updatedData.sell_price = Math.round(subtotal * (1 + totalMarkupPct / 100));

    // Save back to Supabase
    const { error: updateErr } = await adminDb
      .from("estimates")
      .update({
        data: updatedData,
        updated_at: new Date().toISOString(),
      })
      .eq("id", id);

    if (updateErr) {
      return NextResponse.json({ error: `Failed to save: ${updateErr.message}` }, { status: 500 });
    }

    await appendEstimateChangeEvent({
      estimateId: id,
      actorUserId: (existing.user_id as string | null) ?? null,
      eventType: "estimate.markup.updated",
      details: {
        previous: (estData as Record<string, unknown>).markupConfig ?? null,
        next: updatedData.markupConfig,
        totalMarkupPct,
      },
    });

    return NextResponse.json({
      success: true,
      markupConfig: updatedData.markupConfig,
      sellPrice: updatedData.sell_price,
      totalMarkupPct,
    });
  } catch (e) {
    return NextResponse.json({ error: e instanceof Error ? e.message : "Unknown error" }, { status: 500 });
  }
}

// Get markup configuration for an estimate
export async function GET(request: NextRequest, { params }: RouteParams) {
  const { id } = await params;

  const shareToken = request.headers.get("x-share-token")?.trim();
  const authCheck = await requireEstimateAccess(id, shareToken);

  if (!authCheck.authorized) {
    return NextResponse.json(
      { error: authCheck.error },
      { status: authCheck.status || 401 }
    );
  }

  const data = authCheck.data;
  if (!data) {
    return NextResponse.json({ error: "Estimate not found" }, { status: 404 });
  }

  let estData = data.data;
  if (typeof estData === "string") {
    estData = JSON.parse(estData);
  }

  const markupConfig = (estData as Record<string, unknown>).markupConfig || {
    overhead: 10,
    profit: 10,
    bond_insurance: 2.5,
    contingency: 5,
    mobilization: 5,
    distributeEvenly: false,
  };

  return NextResponse.json({ markupConfig });
}
