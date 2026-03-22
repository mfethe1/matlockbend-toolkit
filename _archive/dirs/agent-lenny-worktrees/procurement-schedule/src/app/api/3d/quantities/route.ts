import { NextRequest, NextResponse } from "next/server";

export const dynamic = "force-dynamic";
export const maxDuration = 60;

/**
 * POST /api/3d/quantities
 *
 * Analyzes a construction photo using Claude Vision to extract
 * concrete volume estimates, dimensions, and material quantities.
 *
 * Input: { imageBase64, mimeType } or { imageUrl }
 * Output: { elements[], totalConcreteCY, totalCost, assumptions[] }
 */
export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const { imageBase64, mimeType, imageUrl, thickness, wastePercent } = body;

    const apiKey = process.env.ANTHROPIC_API_KEY;
    if (!apiKey) {
      return NextResponse.json({ error: "ANTHROPIC_API_KEY not configured" }, { status: 500 });
    }

    const { default: Anthropic } = await import("@anthropic-ai/sdk");
    const anthropic = new Anthropic({ apiKey });

    // Build content array
    const content: any[] = [];

    if (imageBase64 && mimeType) {
      content.push({
        type: "image",
        source: { type: "base64", media_type: mimeType, data: imageBase64 },
      });
    } else if (imageUrl) {
      content.push({
        type: "image",
        source: { type: "url", url: imageUrl },
      });
    } else {
      return NextResponse.json({ error: "Provide imageBase64+mimeType or imageUrl" }, { status: 400 });
    }

    const thicknessIn = thickness || 4;
    const waste = wastePercent || 10;

    content.push({
      type: "text",
      text: `You are a construction quantity surveyor. Analyze this construction site photo and estimate concrete quantities.

For each visible concrete element (slabs, footings, walls, columns, curbs, sidewalks, foundations, piers, etc.), provide:
- element type
- estimated dimensions (length, width, thickness/height in feet)
- volume in cubic feet
- volume in cubic yards

Also identify:
- Surface area that needs formwork (SF)
- Estimated rebar requirement (lbs)

Assume ${thicknessIn}" thickness for slabs unless clearly different.
Add ${waste}% waste factor to all volumes.

Return ONLY valid JSON:
{
  "elements": [
    {
      "type": "slab|footing|wall|column|curb|sidewalk|foundation|pier|other",
      "description": "brief description",
      "dimensions": { "length_ft": 0, "width_ft": 0, "height_ft": 0 },
      "volume_cf": 0,
      "volume_cy": 0,
      "formwork_sf": 0,
      "rebar_lbs": 0,
      "confidence": 0.0
    }
  ],
  "summary": {
    "total_volume_cf": 0,
    "total_volume_cy": 0,
    "total_volume_cy_with_waste": 0,
    "waste_percent": ${waste},
    "total_formwork_sf": 0,
    "total_rebar_lbs": 0
  },
  "assumptions": ["list of assumptions made"],
  "scene_description": "brief description of what's visible"
}`,
    });

    const msg = await anthropic.messages.create({
      model: "claude-sonnet-4-6",
      max_tokens: 4096,
      messages: [{ role: "user", content }],
    });

    const text = msg.content[0].type === "text" ? msg.content[0].text : "";
    const jsonMatch = text.match(/```(?:json)?\s*([\s\S]*?)```/) || text.match(/(\{[\s\S]*\})/);

    if (!jsonMatch) {
      return NextResponse.json({ error: "Failed to extract quantities" }, { status: 500 });
    }

    let cleaned = jsonMatch[1].replace(/,\s*}/g, "}").replace(/,\s*]/g, "]");
    // Repair truncated JSON
    let braces = 0, brackets = 0;
    for (const ch of cleaned) {
      if (ch === "{") braces++;
      if (ch === "}") braces--;
      if (ch === "[") brackets++;
      if (ch === "]") brackets--;
    }
    while (brackets > 0) { cleaned += "]"; brackets--; }
    while (braces > 0) { cleaned += "}"; braces--; }

    const parsed = JSON.parse(cleaned);

    // Add cost estimates
    const summary = parsed.summary || {};
    const totalCY = summary.total_volume_cy_with_waste || summary.total_volume_cy || 0;

    const costs = {
      concrete: { cy: totalCY, rate: 185, total: Math.round(totalCY * 185) },
      rebar: { lbs: summary.total_rebar_lbs || 0, rate: 0.85, total: Math.round((summary.total_rebar_lbs || 0) * 0.85) },
      formwork: { sf: summary.total_formwork_sf || 0, rate: 12, total: Math.round((summary.total_formwork_sf || 0) * 12) },
      finishing: { sf: totalCY * 9, rate: 4.5, total: Math.round(totalCY * 9 * 4.5) },
    };
    costs.concrete.total + costs.rebar.total + costs.formwork.total + costs.finishing.total;

    return NextResponse.json({
      ...parsed,
      costs,
      totalEstimatedCost: costs.concrete.total + costs.rebar.total + costs.formwork.total + costs.finishing.total,
      metadata: {
        model: "claude-sonnet-4-6",
        thickness_in: thicknessIn,
        waste_percent: waste,
        pricing: "2025-2026 US national averages",
      },
    });
  } catch (error) {
    console.error("[Quantities] Error:", error);
    return NextResponse.json(
      { error: error instanceof Error ? error.message : "Quantity estimation failed" },
      { status: 500 }
    );
  }
}
