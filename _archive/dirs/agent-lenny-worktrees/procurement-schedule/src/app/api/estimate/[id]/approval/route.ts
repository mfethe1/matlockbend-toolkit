import { NextRequest, NextResponse } from "next/server";
import { createClient } from "@/utils/supabase/server";
import { requireEstimateAccess } from "@/lib/auth-utils";
import {
  appendEstimateChangeEvent,
  getEstimateApproval,
  listEstimateChangeEvents,
  recordEstimateApproval,
} from "@/lib/estimate-governance";

interface RouteParams {
  params: Promise<{ id: string }>;
}

export async function GET(request: NextRequest, { params }: RouteParams) {
  const { id } = await params;
  const shareToken = request.headers.get("x-share-token")?.trim();
  const authCheck = await requireEstimateAccess(id, shareToken);

  if (!authCheck.authorized) {
    return NextResponse.json({ error: authCheck.error }, { status: authCheck.status || 401 });
  }

  const [approval, changeEvents] = await Promise.all([
    getEstimateApproval(id),
    listEstimateChangeEvents(id, 30),
  ]);

  return NextResponse.json({ approval, changeEvents });
}

export async function POST(request: NextRequest, { params }: RouteParams) {
  const { id } = await params;
  const supabase = await createClient();
  const {
    data: { user },
    error: authError,
  } = await supabase.auth.getUser();

  if (authError || !user) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  const authCheck = await requireEstimateAccess(id);
  if (!authCheck.authorized) {
    return NextResponse.json({ error: authCheck.error }, { status: authCheck.status || 401 });
  }

  const body = await request.json().catch(() => ({}));
  const reason = typeof body?.reason === "string" ? body.reason : "";

  const approvalResult = await recordEstimateApproval({
    estimateId: id,
    approvedBy: user.id,
    reason,
  });

  if (!approvalResult.ok) {
    return NextResponse.json({ error: approvalResult.error || "Failed to approve estimate" }, { status: 500 });
  }

  await appendEstimateChangeEvent({
    estimateId: id,
    actorUserId: user.id,
    eventType: "estimate.approved",
    details: {
      reason: reason.trim() || null,
      approvedAt: approvalResult.data?.approved_at,
    },
  });

  return NextResponse.json({ success: true, approval: approvalResult.data });
}
