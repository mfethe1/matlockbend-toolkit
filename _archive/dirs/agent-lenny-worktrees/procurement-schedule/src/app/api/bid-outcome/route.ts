import { NextRequest, NextResponse } from "next/server";
import { createClient as createSupabaseClient } from "@supabase/supabase-js";
import { createClient } from "@/utils/supabase/server";
import { adminDb } from "@/lib/db";

interface BidOutcome {
  estimateId: string;
  outcome: "won" | "lost" | "no_bid" | "pending";
  awardedPrice?: number;
  notes?: string;
  projectType?: string;
  location?: string;
}

type AuthUser = {
  id: string;
  app_metadata?: { role?: string };
  user_metadata?: { role?: string };
};

type BidOutcomeRow = {
  id: string;
  estimate_id: string | null;
  outcome: "won" | "lost" | "no_bid" | "pending";
  total_bid: number | null;
  winning_bid: number | null;
  delta_percent: number | null;
  project_domain: string | null;
  region: string | null;
  created_at: string;
};

function getAdminSupabase() {
  if (!process.env.NEXT_PUBLIC_SUPABASE_URL || !process.env.SUPABASE_SERVICE_ROLE_KEY) {
    return null;
  }

  return createSupabaseClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL,
    process.env.SUPABASE_SERVICE_ROLE_KEY
  );
}

async function requireUser() {
  const supabase = await createClient();
  const {
    data: { user },
    error,
  } = await supabase.auth.getUser();

  if (error || !user) {
    return { user: null, response: NextResponse.json({ error: "Unauthorized" }, { status: 401 }) };
  }

  return { user: user as AuthUser, response: null };
}

async function getOwnedEstimate(estimateId: string, userId: string) {
  if (!adminDb) return null;

  const { data, error } = await adminDb
    .from("estimates")
    .select("id, user_id, organization_id, total")
    .eq("id", estimateId)
    .eq("user_id", userId)
    .single();

  if (error || !data) return null;
  return data;
}

function isAdmin(user: AuthUser): boolean {
  const role = user.app_metadata?.role || user.user_metadata?.role;
  return role === "admin";
}

/**
 * POST /api/bid-outcome
 * Record a bid outcome (won/lost/no_bid/pending) for a given estimate.
 */
export async function POST(request: NextRequest) {
  try {
    const { user, response } = await requireUser();
    if (response || !user) return response!;

    const body: BidOutcome = await request.json();

    if (!body.estimateId || !body.outcome) {
      return NextResponse.json(
        { error: "estimateId and outcome are required" },
        { status: 400 }
      );
    }

    const validOutcomes = ["won", "lost", "no_bid", "pending"];
    if (!validOutcomes.includes(body.outcome)) {
      return NextResponse.json(
        { error: `outcome must be one of: ${validOutcomes.join(", ")}` },
        { status: 400 }
      );
    }

    const ownedEstimate = await getOwnedEstimate(body.estimateId, user.id);
    if (!ownedEstimate) {
      return NextResponse.json({ error: "Estimate not found" }, { status: 404 });
    }

    const supabase = getAdminSupabase();

    // Best-effort save to Supabase (non-fatal if it fails)
    if (supabase) {
      try {
        const estimateTotal =
          typeof ownedEstimate.total === "number" ? ownedEstimate.total : null;

        await supabase.from("bid_outcomes").upsert(
          {
            estimate_id: body.estimateId,
            outcome: body.outcome,
            total_bid: estimateTotal,
            winning_bid: body.awardedPrice ?? null,
            notes: body.notes ?? null,
            project_domain: body.projectType ?? null,
            region: body.location ?? null,
          },
          { onConflict: "estimate_id" }
        );
      } catch {
        // Supabase save failed — non-fatal, continue
        console.warn("bid-outcome: Supabase save failed (non-fatal)");
      }
    }

    return NextResponse.json({
      success: true,
      message: `Bid outcome '${body.outcome}' recorded for estimate ${body.estimateId}`,
    });
  } catch {
    return NextResponse.json(
      { error: "Invalid request body" },
      { status: 400 }
    );
  }
}

/**
 * GET /api/bid-outcome
 * Return bid outcome stats scoped to the authenticated caller.
 * If `scope=all` is requested, only admin users can access global aggregate stats.
 */
export async function GET(request: NextRequest) {
  const emptyStats = {
    total: 0,
    won: 0,
    lost: 0,
    noBid: 0,
    pending: 0,
    winRate: 0,
    avgVariance: 0,
    recentOutcomes: [],
  };

  const { user, response } = await requireUser();
  if (response || !user) return response!;

  const supabase = getAdminSupabase();
  if (!supabase) {
    return NextResponse.json(emptyStats);
  }

  const allScopeRequested = request.nextUrl.searchParams.get("scope") === "all";

  try {
    let outcomes: BidOutcomeRow[] | null = null;

    if (allScopeRequested) {
      if (!isAdmin(user)) {
        return NextResponse.json({ error: "Forbidden" }, { status: 403 });
      }

      const { data } = await supabase
        .from("bid_outcomes")
        .select("*")
        .order("created_at", { ascending: false })
        .limit(100);

      outcomes = (data ?? []) as BidOutcomeRow[];
    } else {
      const { data } = await supabase
        .from("bid_outcomes")
        .select(
          "id, estimate_id, outcome, total_bid, winning_bid, delta_percent, project_domain, region, created_at, estimates!inner(user_id, organization_id)"
        )
        .eq("estimates.user_id", user.id)
        .order("created_at", { ascending: false })
        .limit(100);

      outcomes = ((data ?? []) as Array<BidOutcomeRow & { estimates?: unknown }>).map((item) => {
        const { estimates, ...rest } = item;
        return rest;
      });
    }

    if (!outcomes || outcomes.length === 0) {
      return NextResponse.json(emptyStats);
    }

    const won = outcomes.filter((o) => o.outcome === "won").length;
    const lost = outcomes.filter((o) => o.outcome === "lost").length;
    const noBid = outcomes.filter((o) => o.outcome === "no_bid").length;
    const pending = outcomes.filter((o) => o.outcome === "pending").length;
    const decided = won + lost;
    const winRate = decided > 0 ? Math.round((won / decided) * 100) : 0;

    // Average winning bid on won outcomes with a winning_bid value.
    const wonWithPrice = outcomes.filter(
      (o) => o.outcome === "won" && o.winning_bid != null
    );
    const avgVariance =
      wonWithPrice.length > 0
        ? Math.round(
            wonWithPrice.reduce((sum, o) => sum + Number(o.winning_bid ?? 0), 0) /
              wonWithPrice.length
          )
        : 0;

    return NextResponse.json({
      total: outcomes.length,
      won,
      lost,
      noBid,
      pending,
      winRate,
      avgVariance,
      recentOutcomes: outcomes.slice(0, 10),
    });
  } catch {
    return NextResponse.json(emptyStats);
  }
}
