import { NextRequest, NextResponse } from "next/server";
import { createClient } from "@/utils/supabase/server";
import { adminDb } from "@/lib/db";
import { persistCouncilReport, runReviewCouncil } from "@/lib/agent/review-council";

export async function POST(request: NextRequest) {
  const supabase = await createClient();
  const {
    data: { user },
    error: authError,
  } = await supabase.auth.getUser();

  if (authError || !user) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  let body: { estimateId?: string };
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: "Invalid request body" }, { status: 400 });
  }

  const estimateId = body.estimateId?.trim();
  if (!estimateId) {
    return NextResponse.json({ error: "estimateId is required" }, { status: 400 });
  }

  if (!adminDb) {
    return NextResponse.json({ error: "Database not configured" }, { status: 503 });
  }

  const { data: ownedEstimate, error: ownershipError } = await adminDb
    .from("estimates")
    .select("id")
    .eq("id", estimateId)
    .eq("user_id", user.id)
    .single();

  if (ownershipError || !ownedEstimate) {
    return NextResponse.json({ error: "Estimate not found" }, { status: 404 });
  }

  try {
    const report = await runReviewCouncil(estimateId);
    await persistCouncilReport(report); // best-effort persistence handled internally
    return NextResponse.json({ report });
  } catch (error) {
    const message = error instanceof Error ? error.message : "Failed to run review council";
    return NextResponse.json({ error: message }, { status: 500 });
  }
}
