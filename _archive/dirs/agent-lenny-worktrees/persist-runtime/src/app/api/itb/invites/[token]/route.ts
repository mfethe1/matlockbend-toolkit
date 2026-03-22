import { NextRequest, NextResponse } from "next/server";
import { adminDb } from "@/lib/db";

export async function GET(_request: NextRequest, { params }: { params: Promise<{ token: string }> }) {
  const { token } = await params;

  const { data, error } = await adminDb
    .from("itb_invites")
    .select("id, estimate_id, division_code, division_name, trade_label, subcontractor_email, subcontractor_name, scoped_snapshot, status")
    .eq("invite_token", token)
    .single();

  if (error || !data) {
    return NextResponse.json({ error: "Invite not found" }, { status: 404 });
  }

  const { data: existingSubmission } = await adminDb
    .from("itb_bid_submissions")
    .select("id, quoted_amount, exclusions, lead_time_days, notes, submitted_at")
    .eq("invite_id", data.id)
    .order("submitted_at", { ascending: false })
    .limit(1)
    .maybeSingle();

  return NextResponse.json({
    invite: {
      id: data.id,
      estimateId: data.estimate_id,
      divisionCode: data.division_code,
      divisionName: data.division_name,
      tradeLabel: data.trade_label,
      subcontractorEmail: data.subcontractor_email,
      subcontractorName: data.subcontractor_name,
      status: data.status,
      scopedSnapshot: data.scoped_snapshot,
    },
    existingSubmission,
  });
}
