import { NextRequest, NextResponse } from "next/server";
import { adminDb } from "@/lib/db";
import { createClient } from "@/utils/supabase/server";

export async function POST(request: NextRequest) {
  const body = await request.json().catch(() => null) as {
    inviteToken?: string;
    quotedAmount?: number;
    leadTimeDays?: number;
    exclusions?: string;
    notes?: string;
    bidderName?: string;
    bidderEmail?: string;
  } | null;

  if (!body?.inviteToken || typeof body.quotedAmount !== "number") {
    return NextResponse.json({ error: "inviteToken and quotedAmount are required" }, { status: 400 });
  }

  const invite = await adminDb
    .from("itb_invites")
    .select("id, estimate_id, division_code")
    .eq("invite_token", body.inviteToken)
    .single();

  if (invite.error || !invite.data) {
    return NextResponse.json({ error: "Invite not found" }, { status: 404 });
  }

  const { data, error } = await adminDb
    .from("itb_bid_submissions")
    .upsert({
      invite_id: invite.data.id,
      estimate_id: invite.data.estimate_id,
      division_code: invite.data.division_code,
      quoted_amount: body.quotedAmount,
      lead_time_days: body.leadTimeDays ?? null,
      exclusions: body.exclusions ?? null,
      notes: body.notes ?? null,
      bidder_name: body.bidderName ?? null,
      bidder_email: body.bidderEmail ?? null,
      submitted_at: new Date().toISOString(),
    }, { onConflict: "invite_id" })
    .select("id, invite_id, estimate_id, division_code, quoted_amount, lead_time_days, submitted_at")
    .single();

  if (error || !data) {
    return NextResponse.json({ error: "Failed to submit bid" }, { status: 500 });
  }

  await adminDb.from("itb_invites").update({ status: "responded" }).eq("id", invite.data.id);

  return NextResponse.json({ success: true, submission: data });
}

export async function GET(request: NextRequest) {
  const supabase = await createClient();
  const { data: { user }, error: authError } = await supabase.auth.getUser();
  if (authError || !user) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });

  const estimateId = request.nextUrl.searchParams.get("estimateId");
  const divisionCode = request.nextUrl.searchParams.get("divisionCode");
  if (!estimateId || !divisionCode) {
    return NextResponse.json({ error: "estimateId and divisionCode are required" }, { status: 400 });
  }

  const ownEstimate = await adminDb
    .from("estimates")
    .select("id")
    .eq("id", estimateId)
    .eq("user_id", user.id)
    .single();

  if (ownEstimate.error || !ownEstimate.data) {
    return NextResponse.json({ error: "Estimate not found" }, { status: 404 });
  }

  const { data, error } = await adminDb
    .from("itb_bid_submissions")
    .select("id, invite_id, bidder_name, bidder_email, quoted_amount, exclusions, lead_time_days, notes, submitted_at")
    .eq("estimate_id", estimateId)
    .eq("division_code", divisionCode)
    .order("quoted_amount", { ascending: true });

  if (error) return NextResponse.json({ error: "Failed to load submissions" }, { status: 500 });
  return NextResponse.json({ submissions: data ?? [] });
}
