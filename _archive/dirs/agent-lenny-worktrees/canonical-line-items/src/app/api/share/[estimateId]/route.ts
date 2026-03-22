import { NextRequest, NextResponse } from "next/server";
import { createClient } from "@/utils/supabase/server";
import crypto from "crypto";
import { normalizeEstimateView } from "@/lib/auth-utils";

export const dynamic = "force-dynamic";

/**
 * POST /api/share/[estimateId] — Generate a shareable public link for an estimate.
 * Returns { shareUrl, token } that can be shared without authentication.
 */
export async function POST(
  request: NextRequest,
  { params }: { params: Promise<{ estimateId: string }> }
) {
  try {
    const { estimateId } = await params;
    const supabase = await createClient();

    // Auth check — only estimate owner can generate share links
    const {
      data: { user },
      error: authError,
    } = await supabase.auth.getUser();

    if (authError || !user) {
      return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
    }

    // Check if estimate exists
    const { data: estimate, error: fetchError } = await supabase
      .from("estimates")
      .select("id, user_id")
      .eq("id", estimateId)
      .single();

    if (fetchError || !estimate) {
      return NextResponse.json({ error: "Estimate not found" }, { status: 404 });
    }

    if (estimate.user_id !== user.id) {
      return NextResponse.json({ error: "Estimate not found" }, { status: 404 });
    }

    const payload = await request.json().catch(() => ({}));
    const requestedView = normalizeEstimateView(
      request.nextUrl.searchParams.get("view") || payload?.allowedView || payload?.view || "contractor"
    );

    // Try to set share_token + allowed_view if columns exist, otherwise use ID as token
    let token = estimate.id;
    try {
      const newToken = crypto.randomBytes(9).toString("base64url").slice(0, 12);
      const updatePayload: Record<string, unknown> = { share_token: newToken, allowed_view: requestedView };
      const { error: updateError } = await supabase
        .from("estimates")
        .update(updatePayload)
        .eq("id", estimateId);
      if (!updateError) {
        token = newToken;
      }
    } catch {
      // share_token/allowed_view columns may not exist — use estimate ID
    }

    const baseUrl = process.env.NEXT_PUBLIC_SITE_URL || process.env.SITE_URL || "https://buildbid.app";
    return NextResponse.json({
      shareUrl: `${baseUrl}/share/${token}?view=${requestedView}`,
      token,
      allowedView: requestedView,
    });
  } catch (err) {
    console.error("[Share] Error:", err);
    return NextResponse.json({ error: "Internal error" }, { status: 500 });
  }
}
