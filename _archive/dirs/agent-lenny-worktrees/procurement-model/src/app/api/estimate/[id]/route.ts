import { NextRequest, NextResponse } from "next/server";
import { persistEstimateRevisioned } from "@/lib/estimate-storage";
import { adminDb } from "@/lib/db";
import { createClient } from "@/utils/supabase/server";
import type { Estimate } from "@/types/estimate";
import { persistCouncilReport, runReviewCouncil } from "@/lib/agent/review-council";
import {
  appendEstimateChangeEvent,
  isEstimateApproved,
  summarizeLineItemDiff,
  summarizeMarkupDiff,
} from "@/lib/estimate-governance";
import { canAccessRequestedView, normalizeEstimateView, sanitizeEstimateForView } from "@/lib/auth-utils";

interface RouteParams {
  params: Promise<{ id: string }>;
}

export async function GET(request: NextRequest, { params }: RouteParams) {
  const { id } = await params;

  if (!adminDb) {
    return NextResponse.json({ error: "Database not configured" }, { status: 503 });
  }

  const shareToken = request.headers.get("x-share-token")?.trim();
  const requestedView = normalizeEstimateView(
    request.nextUrl.searchParams.get("view") || request.headers.get("x-view-intent") || "contractor"
  );
  const supabase = await createClient();
  const {
    data: { user },
    error: authError,
  } = await supabase.auth.getUser();

  // Public share-read path (no auth): validate share token at API layer.
  // URL uses /share/[token], so route id is expected to equal the token as well.
  if (!user && shareToken && shareToken === id) {
    const { data: sharedEstimate, error: shareError } = await adminDb
      .from("estimates")
      .select("id, project_name, status, data, revision, created_at, updated_at, share_token, allowed_view")
      .eq("share_token", shareToken)
      .single();

    if (shareError || !sharedEstimate) {
      return NextResponse.json({ error: "Estimate not found" }, { status: 404 });
    }

    const allowedView = normalizeEstimateView(sharedEstimate.allowed_view);
    if (!canAccessRequestedView(allowedView, requestedView)) {
      return NextResponse.json(
        { error: "Requested view is not allowed for this share link", allowedView },
        { status: 403 }
      );
    }

    const sanitized = sanitizeEstimateForView(sharedEstimate, requestedView);
    return NextResponse.json({ estimate: sanitized, allowedView, effectiveView: requestedView });
  }

  if (authError || !user) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  const { data: estimate, error } = await adminDb
    .from("estimates")
    .select("id, user_id, project_name, status, blueprint_url, data, revision, created_at, updated_at")
    .eq("id", id)
    .eq("user_id", user.id)
    .single();

  if (error || !estimate) {
    return NextResponse.json({ error: "Estimate not found" }, { status: 404 });
  }

  return NextResponse.json({ estimate });
}

export async function DELETE(_request: NextRequest, { params }: RouteParams) {
  const { id } = await params;

  if (!adminDb) {
    return NextResponse.json({ error: "Database not configured" }, { status: 503 });
  }

  const supabase = await createClient();
  const {
    data: { user },
    error: authError,
  } = await supabase.auth.getUser();

  if (authError || !user) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  const { data: deleted, error } = await adminDb
    .from("estimates")
    .delete()
    .eq("id", id)
    .eq("user_id", user.id)
    .select("id")
    .maybeSingle();

  if (error) {
    return NextResponse.json({ error: "Failed to delete estimate" }, { status: 500 });
  }

  if (!deleted) {
    return NextResponse.json({ error: "Estimate not found" }, { status: 404 });
  }

  return NextResponse.json({ success: true });
}

export async function POST(request: NextRequest, { params }: RouteParams) {
  const { id } = await params;

  if (!adminDb) {
    return NextResponse.json({ error: "Database not configured" }, { status: 503 });
  }

  const supabase = await createClient();
  const {
    data: { user },
    error: authError,
  } = await supabase.auth.getUser();

  if (authError || !user) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  const { data: ownedEstimate, error: ownershipError } = await adminDb
    .from("estimates")
    .select("id, status, data, revision")
    .eq("id", id)
    .eq("user_id", user.id)
    .single();

  if (ownershipError || !ownedEstimate) {
    return NextResponse.json({ error: "Estimate not found" }, { status: 404 });
  }

  let body: { estimate?: Estimate };
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: "Invalid request body" }, { status: 400 });
  }

  const estimate = body.estimate;

  if (!estimate) {
    return NextResponse.json({ error: "Missing estimate data" }, { status: 400 });
  }

  estimate.id = id;

  if (estimate.status === "finalized") {
    const approved = await isEstimateApproved(id);
    if (!approved) {
      return NextResponse.json(
        { error: "Estimate must be approved before finalizing" },
        { status: 403 }
      );
    }
  }

  const previousData = ownedEstimate?.data;
  const nextData = estimate as unknown as Record<string, unknown>;
  const lineItemDelta = summarizeLineItemDiff(previousData, nextData);
  const markupDelta = summarizeMarkupDiff(previousData, nextData);

  const expectedRevision = typeof estimate.revision === "number"
    ? Math.max(0, Math.floor(estimate.revision))
    : undefined;

  const saveResult = await persistEstimateRevisioned(estimate, user.id, {
    expectedRevision,
  });

  if (saveResult.conflict) {
    return NextResponse.json(
      {
        error: "Estimate has been updated by another session. Reload before saving.",
        code: "REVISION_CONFLICT",
        currentRevision: saveResult.currentRevision ?? null,
      },
      { status: 409 }
    );
  }

  if (!saveResult.ok) {
    return NextResponse.json({ error: saveResult.error || "Failed to save estimate" }, { status: 500 });
  }

  estimate.revision = saveResult.revision;

  if (lineItemDelta.total > 0) {
    await appendEstimateChangeEvent({
      estimateId: id,
      actorUserId: user.id,
      eventType: "estimate.line_items.updated",
      details: lineItemDelta,
    });
  }

  if (markupDelta) {
    await appendEstimateChangeEvent({
      estimateId: id,
      actorUserId: user.id,
      eventType: "estimate.markup.updated",
      details: { changedFields: markupDelta },
    });
  }

  if ((estimate.total ?? 0) > 0) {
    void runReviewCouncil(id)
      .then((report) => persistCouncilReport(report))
      .catch((err) => {
        console.warn("[ReviewCouncil] async auto-trigger failed:", err);
      });
  }

  return NextResponse.json({ success: true, revision: saveResult.revision });
}
