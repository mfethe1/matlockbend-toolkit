/**
 * POST /api/integrations/export
 *
 * Export BuildBid estimate data to PlanSwift or Bluebeam compatible formats.
 *
 * Body: { target: "planswift" | "bluebeam", estimateId: string, format?: "page" | "estimating" }
 */

import { NextRequest, NextResponse } from "next/server";
import { createClient } from "@/utils/supabase/server";
import { exportToPlanSwiftCSV, exportToPlanSwiftEstimatingCSV } from "@/lib/connectors/planswift";
import { exportToBluebeamCSV } from "@/lib/connectors/bluebeam";

export async function POST(req: NextRequest) {
  const supabase = await createClient();
  const { data: { user } } = await supabase.auth.getUser();
  if (!user) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  let body: { target: string; estimateId: string; format?: string };
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "Invalid JSON body" }, { status: 400 });
  }

  const { target, estimateId, format } = body;

  if (!target || !estimateId) {
    return NextResponse.json({ error: "Missing required fields: target, estimateId" }, { status: 400 });
  }

  const { data: estimate, error: fetchErr } = await supabase
    .from("estimates")
    .select("project_name, data")
    .eq("id", estimateId)
    .eq("user_id", user.id)
    .single();

  if (fetchErr || !estimate) {
    return NextResponse.json({ error: "Estimate not found" }, { status: 404 });
  }

  const estimateData = estimate.data as any;
  const lineItems = estimateData?.lineItems ?? [];
  const projectName = estimate.project_name ?? "BuildBid Export";

  if (lineItems.length === 0) {
    return NextResponse.json({ error: "Estimate has no line items to export" }, { status: 400 });
  }

  let csv: string;
  let filename: string;

  switch (target.toLowerCase()) {
    case "planswift": {
      if (format === "estimating") {
        csv = exportToPlanSwiftEstimatingCSV(lineItems, projectName);
        filename = `${projectName.replace(/\s+/g, "_")}_planswift_estimating.csv`;
      } else {
        csv = exportToPlanSwiftCSV(lineItems, projectName);
        filename = `${projectName.replace(/\s+/g, "_")}_planswift.csv`;
      }
      break;
    }
    case "bluebeam": {
      csv = exportToBluebeamCSV(lineItems, projectName);
      filename = `${projectName.replace(/\s+/g, "_")}_bluebeam_markups.csv`;
      break;
    }
    default:
      return NextResponse.json({ error: `Unknown target: ${target}. Supported: planswift, bluebeam` }, { status: 400 });
  }

  console.log(`[Integration Export] ${target}: exported ${lineItems.length} items for estimate ${estimateId}`);

  return new NextResponse(csv, {
    status: 200,
    headers: {
      "Content-Type": "text/csv; charset=utf-8",
      "Content-Disposition": `attachment; filename="${filename}"`,
    },
  });
}
