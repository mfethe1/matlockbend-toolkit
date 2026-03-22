/**
 * Firecrawl Scraper Module
 *
 * Scrapes construction bid data from public forums and uses Claude to
 * parse unstructured posts into structured MarketBidData records.
 *
 * Data sources:
 *   - Reddit r/construction, r/HomeImprovement, r/homebuilding  (public JSON API)
 *   - Firecrawl API (optional, activated via FIRECRAWL_API_KEY env var)
 *
 * BLS integration:
 *   - OES wage series for construction trades by metro area
 *   - No API key required for the public v2 endpoint
 */

import Anthropic from "@anthropic-ai/sdk";
import {
  type MarketBidData,
  type LaborRate,
  normalizeMarketBidData,
} from "./market-data";

// ── Types ──────────────────────────────────────────────────────────────────

export interface RawPost {
  title: string;
  body: string;
  url: string;
  subreddit?: string;
  date: string;
}

interface BLSSeries {
  seriesID: string;
  data: Array<{
    year: string;
    period: string;
    value: string;
    footnotes: unknown[];
  }>;
}

interface BLSResponse {
  status: string;
  Results: {
    series: BLSSeries[];
  };
}

// ── Source URLs ────────────────────────────────────────────────────────────

const DEFAULT_REDDIT_SOURCES: readonly string[] = [
  "https://www.reddit.com/r/construction/search.json?q=bid+cost+sqft&sort=new&limit=25",
  "https://www.reddit.com/r/HomeImprovement/search.json?q=cost+estimate+sqft&sort=new&limit=25",
  "https://www.reddit.com/r/homebuilding/search.json?q=build+cost+per+sqft&sort=new&limit=25",
];

// ── BLS lookup tables ──────────────────────────────────────────────────────

/** BLS Metropolitan Statistical Area codes */
const BLS_METRO_CODES: Readonly<Record<string, string>> = {
  "New York, NY": "M35620",
  "Los Angeles, CA": "M31080",
  "Chicago, IL": "M16980",
  "Houston, TX": "M26420",
  "Phoenix, AZ": "M38060",
  "Philadelphia, PA": "M37980",
  "San Antonio, TX": "M41700",
  "San Diego, CA": "M41740",
  "Dallas, TX": "M19100",
  "Seattle, WA": "M42660",
  "Denver, CO": "M19740",
  "Boston, MA": "M14460",
  "Austin, TX": "M12420",
  "Nashville, TN": "M34980",
  "Miami, FL": "M33100",
};

/** BLS OES occupation codes for construction trades */
const BLS_OCCUPATION_CODES: Readonly<Record<string, string>> = {
  Electrician: "47-2111",
  Plumber: "47-2152",
  Carpenter: "47-2031",
  Drywall: "47-2081",
  Painter: "47-2141",
  HVAC: "49-9021",
  Mason: "47-2021",
  Roofer: "47-2181",
};

// ── Reddit fetch ───────────────────────────────────────────────────────────

/**
 * Fetch posts from the Reddit public JSON API (no auth required).
 */
async function fetchRedditPosts(url: string): Promise<RawPost[]> {
  try {
    const response = await fetch(url, {
      headers: {
        "User-Agent": "BuildBid/1.0 (construction bid analysis)",
        Accept: "application/json",
      },
      signal: AbortSignal.timeout(10_000),
    });

    if (!response.ok) return [];

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const json = (await response.json()) as any;
    const posts: RawPost[] = [];

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    for (const child of (json?.data?.children as any[]) ?? []) {
      const post = child.data;
      if (!post?.selftext || post.selftext === "[removed]") continue;

      posts.push({
        title: (post.title as string) ?? "",
        body: (post.selftext as string) ?? "",
        url: `https://reddit.com${(post.permalink as string) ?? ""}`,
        subreddit: (post.subreddit as string) ?? "",
        date: new Date(((post.created_utc as number) ?? 0) * 1000)
          .toISOString()
          .split("T")[0],
      });
    }

    return posts;
  } catch {
    return [];
  }
}

// ── Firecrawl fetch ────────────────────────────────────────────────────────

async function scrapeWithFirecrawl(
  sources: readonly string[],
  apiKey: string
): Promise<RawPost[]> {
  const posts: RawPost[] = [];

  for (const url of sources) {
    try {
      const response = await fetch("https://api.firecrawl.dev/v1/scrape", {
        method: "POST",
        headers: {
          Authorization: `Bearer ${apiKey}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          url,
          formats: ["markdown"],
          onlyMainContent: true,
        }),
        signal: AbortSignal.timeout(30_000),
      });

      if (!response.ok) continue;

      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      const data = (await response.json()) as any;
      const content = (data?.data?.markdown as string) ?? "";
      if (!content) continue;

      posts.push({
        title: "Forum page",
        body: content,
        url,
        date: new Date().toISOString().split("T")[0],
      });
    } catch {
      // Continue to next source on error
    }
  }

  return posts;
}

async function scrapeWithFetch(
  sources: readonly string[]
): Promise<RawPost[]> {
  const all: RawPost[] = [];
  for (const source of sources) {
    if (source.includes("reddit.com")) {
      const posts = await fetchRedditPosts(source);
      all.push(...posts);
    }
  }
  return all;
}

// ── Public scraping entry-point ────────────────────────────────────────────

/**
 * Scrape construction forum posts.
 * Uses Firecrawl if `FIRECRAWL_API_KEY` is set; otherwise falls back to
 * direct Reddit JSON API calls.
 */
export async function scrapeForumPosts(
  sources: readonly string[] = DEFAULT_REDDIT_SOURCES
): Promise<RawPost[]> {
  const firecrawlKey = process.env.FIRECRAWL_API_KEY;
  if (firecrawlKey) {
    return scrapeWithFirecrawl(sources, firecrawlKey);
  }
  return scrapeWithFetch(sources);
}

// ── Claude parsing ─────────────────────────────────────────────────────────

const PARSE_SYSTEM_PROMPT = `You are a construction cost analyst. Extract structured bid information from forum posts. Return ONLY valid JSON, no prose.`;

const PARSE_USER_TEMPLATE = (postsText: string) => `
Analyze these construction forum posts and extract structured bid data.

Return a JSON array. Each element must have these fields:
{
  "jobType": "new construction | kitchen remodel | bathroom remodel | addition | renovation | roofing | other",
  "location": "City, State (or 'Unknown')",
  "sqft": <number, 0 if unknown>,
  "totalCost": <number USD, 0 if unknown>,
  "tradeBreakdowns": {
    "Framing": <number>,
    "Electrical": <number>,
    "Plumbing": <number>,
    "HVAC": <number>,
    "Roofing": <number>,
    "Drywall": <number>,
    "Flooring": <number>,
    "Painting": <number>
    // Only include trades explicitly mentioned with costs
  },
  "sourceUrl": "<post URL>",
  "date": "YYYY-MM-DD",
  "rawText": "<brief excerpt with cost details, max 200 chars>"
}

Rules:
- Skip posts with no numeric cost data
- Only include tradeBreakdowns entries where a specific dollar amount is mentioned
- All numbers must be plain numbers (no $ or commas)

Posts:
${postsText}

Return ONLY the JSON array.`.trim();

/**
 * Parse raw forum posts into structured MarketBidData using Claude.
 * Processes posts in batches of 5 to respect token limits.
 */
export async function parsePostsWithClaude(
  posts: RawPost[]
): Promise<MarketBidData[]> {
  const anthropic = new Anthropic({
    apiKey: process.env.ANTHROPIC_API_KEY,
  });

  const results: MarketBidData[] = [];
  const batchSize = 5;

  for (let i = 0; i < posts.length; i += batchSize) {
    const batch = posts.slice(i, i + batchSize);
    const postsText = batch
      .map(
        (p, idx) =>
          `--- Post ${idx + 1} ---\nTitle: ${p.title}\nURL: ${p.url}\nDate: ${p.date}\nContent:\n${p.body.slice(0, 1_500)}`
      )
      .join("\n\n");

    try {
      const message = await anthropic.messages.create({
        model: "claude-3-5-haiku-20241022",
        max_tokens: 2_048,
        system: PARSE_SYSTEM_PROMPT,
        messages: [
          {
            role: "user",
            content: PARSE_USER_TEMPLATE(postsText),
          },
        ],
      });

      const block = message.content[0];
      if (block.type !== "text") continue;

      // Extract the JSON array from the response
      const jsonMatch = block.text.match(/\[[\s\S]*\]/);
      if (!jsonMatch) continue;

      const parsed = JSON.parse(jsonMatch[0]) as Partial<MarketBidData>[];
      for (const item of parsed) {
        // Ensure sourceUrl falls back to the first post in the batch
        if (!item.sourceUrl) item.sourceUrl = batch[0]?.url ?? "";
        const normalized = normalizeMarketBidData(item);
        if (normalized) results.push(normalized);
      }
    } catch {
      // Skip failed batches — continue with remaining
      continue;
    }
  }

  return results;
}

// ── BLS API integration ────────────────────────────────────────────────────

/**
 * Fetch trade-specific wage data from the BLS public OES API (v2).
 * No API key is required for basic multi-series requests.
 *
 * Series ID format for OES:
 *   - National:   OEUN000000{occupationCode_no_dash}03   (03 = median hourly wage)
 *   - Metro area: OEUM{areaCode}{occupationCode_no_dash}03
 *
 * Docs: https://www.bls.gov/developers/api_signature_v2.htm
 */
export async function fetchBLSWageData(
  location: string = "National Average"
): Promise<LaborRate[]> {
  const areaCode = BLS_METRO_CODES[location];
  const rates: LaborRate[] = [];

  // Build series IDs and a reverse lookup map
  const tradeMap: Record<string, string> = {};
  const seriesIds: string[] = [];

  for (const [trade, occCode] of Object.entries(BLS_OCCUPATION_CODES)) {
    const occ = occCode.replace("-", ""); // "47-2111" → "472111"
    const seriesId = areaCode
      ? `OEUM${areaCode}${occ}03`
      : `OEUN000000${occ}03`;
    seriesIds.push(seriesId);
    tradeMap[seriesId] = trade;
  }

  if (seriesIds.length === 0) return rates;

  try {
    const response = await fetch(
      "https://api.bls.gov/publicAPI/v2/timeseries/data/",
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          seriesid: seriesIds.slice(0, 25), // BLS limit: 25 per request
          startyear: "2023",
          endyear: "2024",
        }),
        signal: AbortSignal.timeout(15_000),
      }
    );

    if (!response.ok) return rates;

    const data = (await response.json()) as BLSResponse;

    for (const series of data?.Results?.series ?? []) {
      const trade = tradeMap[series.seriesID];
      if (!trade) continue;

      // Most recent data point is first in the array
      const latest = series.data?.[0];
      if (!latest?.value || latest.value === "-") continue;

      const hourlyRate = parseFloat(latest.value);
      if (isNaN(hourlyRate) || hourlyRate <= 0) continue;

      // period "A01" = annual average, "M06" = June, etc.
      const month = latest.period === "A01" ? "01" : "06";

      rates.push({
        trade,
        hourlyRate,
        location,
        source: "BLS",
        date: `${latest.year}-${month}-01`,
      });
    }
  } catch {
    // BLS API unavailable — return empty; caller should fall back to static data
  }

  return rates;
}

// ── Combined pipeline ──────────────────────────────────────────────────────

/**
 * Run the full market data fetch pipeline:
 *  1. Scrape forum posts (Reddit or Firecrawl)
 *  2. Parse with Claude
 *  3. Fetch BLS wage data for the given location
 *
 * All steps degrade gracefully — a failed sub-step returns empty arrays.
 */
export async function fetchAllMarketData(
  location: string = "National Average"
): Promise<{ bids: MarketBidData[]; laborRates: LaborRate[] }> {
  const [posts, laborRates] = await Promise.all([
    scrapeForumPosts(),
    fetchBLSWageData(location),
  ]);

  const bids = posts.length > 0 ? await parsePostsWithClaude(posts) : [];

  return { bids, laborRates };
}
