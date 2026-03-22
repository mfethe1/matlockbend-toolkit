import { NextRequest, NextResponse } from "next/server";
import { cookies } from "next/headers";
import { createServerClient } from "@supabase/ssr";
import { adminDb } from "@/lib/db";

export const dynamic = "force-dynamic";

/**
 * GET /api/estimates — List all estimates for the authenticated user.
 * Returns estimates from the database (persistent, survives deploys).
 */
export async function GET(request: NextRequest) {
  const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL ?? "";
  const supabaseAnonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY ?? "";

  if (!supabaseUrl || !supabaseAnonKey) {
    return NextResponse.json({ estimates: [], message: "Database not configured" });
  }

  try {
    const cookieStore = await cookies();
    const supabase = createServerClient(supabaseUrl, supabaseAnonKey, {
      cookies: {
        getAll() { return cookieStore.getAll(); },
        setAll() { /* read-only */ },
      },
    });

    const { data: { user }, error: authError } = await supabase.auth.getUser();
    if (authError || !user) {
      return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
    }

    if (!adminDb) {
      return NextResponse.json({ estimates: [], message: "No database connection" });
    }

    const { data: estimates, error } = await adminDb
      .from("estimates")
      .select("id, project_name, status, created_at, updated_at")
      .eq("user_id", user.id)
      .order("created_at", { ascending: false })
      .limit(50);

    if (error) {
      console.error("[Estimates] List error:", error);
      return NextResponse.json({ estimates: [] });
    }

    // Also get user credits and subscription info
    const { data: profile } = await adminDb
      .from("profiles")
      .select("credits, subscription_tier, subscription_status, monthly_credit_limit")
      .eq("id", user.id)
      .single();

    return NextResponse.json({
      estimates: estimates ?? [],
      credits: profile?.credits ?? 3,
      subscriptionTier: profile?.subscription_tier ?? "free",
      subscriptionStatus: profile?.subscription_status ?? "inactive",
      monthlyLimit: profile?.monthly_credit_limit ?? 3,
      userId: user.id,
    });
  } catch (err) {
    console.error("[Estimates] Error:", err);
    return NextResponse.json({ error: "Failed to load estimates" }, { status: 500 });
  }
}
