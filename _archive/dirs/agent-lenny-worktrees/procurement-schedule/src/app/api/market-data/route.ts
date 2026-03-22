import { NextResponse } from "next/server";
import {
  initMarketDataTables,
  scrapeMarketData,
  getLocalityMultiplier,
} from "@/lib/market-data";
import { createClient } from "@/utils/supabase/server";

// GET /api/market-data?region=Indianapolis&state=IN
// Returns locality multipliers for a region
export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const region = searchParams.get("region") || undefined;
  const state = searchParams.get("state") || undefined;

  const multiplier = getLocalityMultiplier(region, state);

  return NextResponse.json({
    status: "ok",
    multiplier,
    description: `Costs in ${multiplier.region} are ${
      multiplier.overallMultiplier > 1
        ? `${((multiplier.overallMultiplier - 1) * 100).toFixed(0)}% above`
        : `${((1 - multiplier.overallMultiplier) * 100).toFixed(0)}% below`
    } the national average`,
  });
}

// POST /api/market-data — init tables + trigger scrape
export async function POST(request: Request) {
  try {
    const supabase = await createClient();
    const {
      data: { user },
      error: authError,
    } = await supabase.auth.getUser();

    if (authError || !user) {
      return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
    }

    const body = await request.json().catch(() => ({}));

    // Always init tables
    await initMarketDataTables();

    // If firecrawl API key provided, run scrape
    if (body.firecrawlApiKey) {
      const results = await scrapeMarketData(body.firecrawlApiKey);
      return NextResponse.json({ status: "ok", action: "scrape", results });
    }

    return NextResponse.json({ status: "ok", action: "init", message: "Market data tables initialized" });
  } catch (err: any) {
    return NextResponse.json({ status: "error", message: err.message }, { status: 500 });
  }
}
