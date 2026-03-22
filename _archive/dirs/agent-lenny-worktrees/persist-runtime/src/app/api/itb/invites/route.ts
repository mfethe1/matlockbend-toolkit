import { NextRequest, NextResponse } from "next/server";
import { adminDb } from "@/lib/db";
import { createClient } from "@/utils/supabase/server";
import { buildTradeSnapshot, newInviteToken, toLineItems } from "@/lib/itb";

type AuthUser = { id: string };

async function requireUser() {
  const supabase = await createClient();
  const { data: { user }, error } = await supabase.auth.getUser();
  if (error || !user) return { user: null, response: NextResponse.json({ error: "Unauthorized" }, { status: 401 }) };
  return { user: user as AuthUser, response: null };
}

export async function POST(request: NextRequest) {
  const { user, response } = await requireUser();
  if (response || !user) return response!;

  const body = await request.json().catch(() => null) as {
    estimateId?: string;
    divisionCode?: string;
    subcontractorEmail?: string;
    subcontractorName?: string;
  } | null;

  if (!body?.estimateId || !body?.divisionCode || !body?.subcontractorEmail) {
    return NextResponse.json({ error: "estimateId, divisionCode, and subcontractorEmail are required" }, { status: 400 });
  }

  const estimateQuery = await adminDb
    .from("estimates")
    .select("id, project_name, user_id, data")
    .eq("id", body.estimateId)
    .eq("user_id", user.id)
    .single();

  if (estimateQuery.error || !estimateQuery.data) {
    return NextResponse.json({ error: "Estimate not found" }, { status: 404 });
  }

  const lineItems = toLineItems((estimateQuery.data.data as { lineItems?: unknown })?.lineItems);
  const snapshot = buildTradeSnapshot({
    estimateId: estimateQuery.data.id,
    projectName: estimateQuery.data.project_name,
    divisionCode: body.divisionCode,
    lineItems,
  });

  if (!snapshot) {
    return NextResponse.json({ error: "Division not found in estimate" }, { status: 404 });
  }

  const token = newInviteToken();
  const insert = await adminDb.from("itb_invites").insert({
    estimate_id: body.estimateId,
    division_code: snapshot.divisionCode,
    division_name: snapshot.divisionName,
    trade_label: snapshot.tradeLabel,
    subcontractor_email: body.subcontractorEmail,
    subcontractor_name: body.subcontractorName ?? null,
    invite_token: token,
    scoped_snapshot: snapshot,
    created_by: user.id,
  }).select("id, invite_token").single();

  if (insert.error || !insert.data) {
    return NextResponse.json({ error: "Failed to create invite" }, { status: 500 });
  }

  return NextResponse.json({
    success: true,
    inviteId: insert.data.id,
    inviteToken: insert.data.invite_token,
    inviteUrl: `/itb/${insert.data.invite_token}`,
    scope: {
      estimateId: snapshot.estimateId,
      divisionCode: snapshot.divisionCode,
      lineItemCount: snapshot.itemCount,
    },
  });
}

export async function GET(request: NextRequest) {
  const { user, response } = await requireUser();
  if (response || !user) return response!;

  const estimateId = request.nextUrl.searchParams.get("estimateId");

  let query = adminDb
    .from("itb_invites")
    .select("id, estimate_id, division_code, division_name, trade_label, subcontractor_email, subcontractor_name, invite_token, status, created_at")
    .eq("created_by", user.id)
    .order("created_at", { ascending: false })
    .limit(200);

  if (estimateId) query = query.eq("estimate_id", estimateId);

  const { data, error } = await query;
  if (error) return NextResponse.json({ error: "Failed to load invites" }, { status: 500 });

  return NextResponse.json({ invites: data ?? [] });
}
