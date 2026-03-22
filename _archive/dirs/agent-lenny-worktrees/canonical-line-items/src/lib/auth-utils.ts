import { createClient } from "@/utils/supabase/server";
import { adminDb } from "@/lib/db";

export type EstimateView = "contractor" | "customer" | "subcontractor";

const VIEW_RANK: Record<EstimateView, number> = {
  subcontractor: 1,
  customer: 2,
  contractor: 3,
};

export function normalizeEstimateView(view: string | null | undefined): EstimateView {
  if (view === "customer" || view === "subcontractor" || view === "contractor") {
    return view;
  }
  return "contractor";
}

export function canAccessRequestedView(allowedView: EstimateView, requestedView: EstimateView): boolean {
  return VIEW_RANK[requestedView] <= VIEW_RANK[allowedView];
}

export function sanitizeEstimateForView(data: any, view: EstimateView): any {
  if (view !== "subcontractor") {
    return data;
  }

  const raw = data?.data ?? data;
  const lineItems = (raw?.lineItems ?? raw?.line_items ?? []).map((item: any) => ({
    ...item,
    unitCost: 0,
    totalCost: 0,
  }));

  if (data?.data) {
    return {
      ...data,
      data: {
        ...raw,
        lineItems,
        line_items: lineItems,
        subtotal: 0,
        total: 0,
      },
    };
  }

  return {
    ...raw,
    lineItems,
    line_items: lineItems,
    subtotal: 0,
    total: 0,
  };
}

export async function requireEstimateAccess(
  estimateId: string,
  shareToken?: string | null,
  requestedView?: EstimateView
): Promise<{ authorized: boolean; error?: string; status?: number; data?: any; allowedView?: EstimateView; effectiveView?: EstimateView }> {
  if (!adminDb) {
    return { authorized: false, error: "Database not available", status: 503 };
  }

  // 1. Check share token if provided
  if (shareToken) {
    const { data: sharedData, error: shareError } = await adminDb
      .from("estimates")
      .select("*")
      .eq("id", estimateId)
      .eq("share_token", shareToken)
      .single();

    if (!shareError && sharedData) {
      const allowedView = normalizeEstimateView(sharedData.allowed_view);
      const requested = normalizeEstimateView(requestedView);
      const effectiveView = canAccessRequestedView(allowedView, requested)
        ? requested
        : allowedView;

      return {
        authorized: true,
        data: sanitizeEstimateForView(sharedData, effectiveView),
        allowedView,
        effectiveView,
      };
    }
  }

  // 2. Check user authentication
  const supabase = await createClient();
  const { data: { user }, error: authError } = await supabase.auth.getUser();

  if (authError || !user) {
    return { authorized: false, error: "Unauthorized", status: 401 };
  }

  // 3. Verify ownership
  const { data: ownedData, error: ownershipError } = await adminDb
    .from("estimates")
    .select("*")
    .eq("id", estimateId)
    .eq("user_id", user.id)
    .single();

  if (ownershipError || !ownedData) {
    return { authorized: false, error: "Estimate not found or unauthorized", status: 404 };
  }

  return { authorized: true, data: ownedData };
}
