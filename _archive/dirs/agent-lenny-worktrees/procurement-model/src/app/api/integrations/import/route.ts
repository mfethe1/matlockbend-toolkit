/**
 * POST /api/integrations/import
 *
 * Unified import endpoint for PlanSwift, Bluebeam, and QuickBooks data.
 * Accepts CSV/JSON payloads and returns BuildBid-compatible line items.
 *
 * Body: { source: "planswift" | "bluebeam" | "quickbooks", data: string, estimateId?: string }
 */

import { NextRequest, NextResponse } from "next/server";
import { createClient } from "@/utils/supabase/server";
import { importPlanSwiftCSV } from "@/lib/connectors/planswift";
import { parseBluebeamMarkupCSV, bluebeamMarkupsToLineItems } from "@/lib/connectors/bluebeam";

export async function POST(req: NextRequest) {
  const supabase = await createClient();
  const { data: { user } } = await supabase.auth.getUser();
  if (!user) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  let body: { source: string; data: string; estimateId?: string };
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "Invalid JSON body" }, { status: 400 });
  }

  const { source, data: csvData, estimateId } = body;

  if (!source || !csvData) {
    return NextResponse.json({ error: "Missing required fields: source, data" }, { status: 400 });
  }

  let lineItems: any[];

  switch (source.toLowerCase()) {
    case "planswift": {
      lineItems = importPlanSwiftCSV(csvData);
      break;
    }
    case "bluebeam": {
      const markups = parseBluebeamMarkupCSV(csvData);
      lineItems = bluebeamMarkupsToLineItems(markups);
      break;
    }
    case "quickbooks": {
      // QuickBooks CSV import (for offline item lists exported from QBO)
      // For live API integration, use /api/integrations/quickbooks with action=import-items
      const { parseQuickBooksItemCSV } = await import("@/lib/connectors/quickbooks-csv");
      lineItems = parseQuickBooksItemCSV(csvData);
      break;
    }
    default:
      return NextResponse.json({ error: `Unknown source: ${source}. Supported: planswift, bluebeam, quickbooks` }, { status: 400 });
  }

  console.log(`[Integration Import] ${source}: parsed ${lineItems.length} line items for user ${user.id}`);

  // If estimateId provided, merge into existing estimate
  if (estimateId) {
    const { data: existing, error: fetchErr } = await supabase
      .from("estimates")
      .select("data")
      .eq("id", estimateId)
      .eq("user_id", user.id)
      .single();

    if (fetchErr || !existing) {
      return NextResponse.json({ error: "Estimate not found" }, { status: 404 });
    }

    const existingData = existing.data as any;
    const mergedItems = [...(existingData?.lineItems ?? []), ...lineItems];

    const { error: updateErr } = await supabase
      .from("estimates")
      .update({
        data: { ...existingData, lineItems: mergedItems },
        updated_at: new Date().toISOString(),
      })
      .eq("id", estimateId);

    if (updateErr) {
      return NextResponse.json({ error: "Failed to merge line items" }, { status: 500 });
    }

    return NextResponse.json({
      success: true,
      source,
      imported: lineItems.length,
      totalItems: mergedItems.length,
      estimateId,
    });
  }

  return NextResponse.json({
    success: true,
    source,
    imported: lineItems.length,
    lineItems,
  });
}
