import { NextRequest, NextResponse } from "next/server";

export const dynamic = "force-dynamic";
export const maxDuration = 120;

/**
 * POST /api/vision/text-to-plan
 * 
 * Generates a 3D floor plan from a text description using Claude.
 * Returns wall segments, room labels, and construction line items
 * ready for Three.js rendering.
 */
export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const { description } = body as { description: string };

    if (!description || description.trim().length < 5) {
      return NextResponse.json(
        { error: "Provide a building description (e.g., '3 bedroom ranch, 2000 sqft')" },
        { status: 400 }
      );
    }

    const { default: Anthropic } = await import("@anthropic-ai/sdk");
    const anthropic = new Anthropic({ apiKey: process.env.ANTHROPIC_API_KEY! });

    const msg = await anthropic.messages.create({
      model: "claude-sonnet-4-6",
      max_tokens: 4096,
      messages: [
        {
          role: "user",
          content: `You are an architectural floor plan generator. Given a building description, generate a detailed floor plan with wall segments, room labels, and construction line items.

DESCRIPTION: ${description}

Return ONLY valid JSON with this exact structure:
{
  "walls": [
    {
      "start": [x1, y1],
      "end": [x2, y2],
      "height": 2.7,
      "thickness": 0.20,
      "color": "#64748b",
      "type": "exterior"
    }
  ],
  "rooms": [
    {
      "label": "Living Room",
      "center": [x, y],
      "area_sqft": 250,
      "width": 5.0,
      "depth": 4.5
    }
  ],
  "line_items": [
    {
      "description": "item description",
      "quantity": 1,
      "unit": "SF",
      "unit_price": 10.00,
      "total": 10.00
    }
  ],
  "metadata": {
    "total_sqft": 2000,
    "stories": 1,
    "style": "ranch"
  }
}

RULES:
- All coordinates in METERS, origin at (0,0) bottom-left
- Exterior walls: thickness 0.20m, color "#64748b"
- Interior walls: thickness 0.12m, color "#94a3b8"
- Load-bearing walls: thickness 0.15m, color "#475569"
- Wall height: 2.7m standard
- Include all rooms: bedrooms, bathrooms, kitchen, living, dining, garage, closets, hallways
- Line items should use 2025 residential construction pricing (USD)
- Make the floor plan realistic and buildable
- Walls must form closed rooms (connect properly)`
        }
      ]
    });

    const text = msg.content[0].type === "text" ? msg.content[0].text : "";
    
    // Parse JSON from response
    let parsed;
    const jsonMatch = text.match(/```(?:json)?\s*([\s\S]*?)```/) || text.match(/(\{[\s\S]*\})/);
    if (jsonMatch) {
      const cleaned = jsonMatch[1]
        .replace(/,\s*}/g, "}")
        .replace(/,\s*]/g, "]");
      parsed = JSON.parse(cleaned);
    } else {
      return NextResponse.json({ error: "Failed to generate floor plan" }, { status: 500 });
    }

    return NextResponse.json(parsed);
  } catch (error) {
    console.error("[Text-to-Plan] Error:", error);
    return NextResponse.json(
      { error: error instanceof Error ? error.message : "Failed to generate floor plan" },
      { status: 500 }
    );
  }
}
