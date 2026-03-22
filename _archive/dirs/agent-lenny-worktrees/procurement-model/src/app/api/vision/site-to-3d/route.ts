import { NextRequest, NextResponse } from "next/server";

export const dynamic = "force-dynamic";
export const maxDuration = 120;

/**
 * POST /api/vision/site-to-3d
 * 
 * Extracts real-world coordinates, scale bars, lot boundaries, roads, and utilities
 * from site plan images/PDFs, then generates a 3D scene description for Three.js.
 * 
 * Input: { imageBase64, mimeType, filename } or { estimateId }
 * Output: { terrain, lots, roads, utilities, buildings, metadata }
 */
export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const { imageBase64, mimeType, filename, estimateId, description } = body;

    const { default: Anthropic } = await import("@anthropic-ai/sdk");
    const anthropic = new Anthropic({ apiKey: process.env.ANTHROPIC_API_KEY! });

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    let content: any[];

    if (imageBase64 && mimeType) {
      const srcType = mimeType.startsWith("image/") ? "image" as const : "document" as const;
      content = [
        { type: srcType, source: { type: "base64" as const, media_type: mimeType as any, data: imageBase64 } },
        { type: "text", text: EXTRACTION_PROMPT }
      ];
    } else if (description) {
      content = [{ type: "text", text: `Generate a 3D site plan for: ${description}\n\n${EXTRACTION_PROMPT}` }];
    } else {
      return NextResponse.json({ error: "Provide imageBase64+mimeType or description" }, { status: 400 });
    }

    const msg = await anthropic.messages.create({
      model: "claude-sonnet-4-6",
      max_tokens: 8192,
      messages: [{ role: "user", content }]
    });

    const text = msg.content[0].type === "text" ? msg.content[0].text : "";

    // Parse JSON with repair for truncated responses
    const jsonMatch = text.match(/```(?:json)?\s*([\s\S]*?)```/) || text.match(/(\{[\s\S]*\})/);
    if (!jsonMatch) {
      return NextResponse.json({ error: "Failed to extract 3D data" }, { status: 500 });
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

    return NextResponse.json(parsed);
  } catch (error) {
    console.error("[Site-to-3D] Error:", error);
    return NextResponse.json(
      { error: error instanceof Error ? error.message : "3D generation failed" },
      { status: 500 }
    );
  }
}

const EXTRACTION_PROMPT = `You are a GIS/surveying expert and 3D modeler. Analyze this site plan and extract ALL geospatial data for a 3D Three.js visualization.

Return ONLY valid JSON with this structure:

{
  "metadata": {
    "project_name": "name",
    "scale": "1 inch = 50 feet",
    "scale_factor": 50,
    "total_acres": 0,
    "coordinate_system": "NAD83 State Plane / local grid",
    "north_arrow_degrees": 0,
    "datum": "NAVD88",
    "location": { "city": "", "county": "", "state": "" }
  },
  "boundary": {
    "vertices": [[x, y], [x, y]],
    "bearings": [
      { "bearing": "N88°53'04\\"E", "distance_ft": 1262.07 }
    ],
    "total_perimeter_ft": 0
  },
  "terrain": {
    "contours": [
      { "elevation_ft": 1000, "points": [[x, y], [x, y]] }
    ],
    "high_point_ft": 0,
    "low_point_ft": 0,
    "cut_cy": 0,
    "fill_cy": 0
  },
  "lots": [
    {
      "id": "Lot 1",
      "vertices": [[x, y], [x, y]],
      "area_sf": 0,
      "frontage_ft": 0,
      "buildable": true
    }
  ],
  "roads": [
    {
      "name": "Road A",
      "centerline": [[x, y], [x, y]],
      "width_ft": 50,
      "length_ft": 0,
      "type": "local_street",
      "stations": [
        { "station": "0+00", "x": 0, "y": 0 }
      ]
    }
  ],
  "utilities": {
    "sanitary_sewer": [
      {
        "name": "SS-A",
        "path": [[x, y], [x, y]],
        "pipe_size_in": 8,
        "material": "PVC",
        "manholes": [
          { "id": "MH-1", "x": 0, "y": 0, "rim_elev": 0, "invert_elev": 0, "depth_ft": 0 }
        ]
      }
    ],
    "storm_drainage": [
      {
        "name": "Storm-100",
        "path": [[x, y], [x, y]],
        "pipe_size_in": 15,
        "structures": [
          { "type": "catch_basin", "x": 0, "y": 0 }
        ]
      }
    ],
    "water_main": [
      {
        "path": [[x, y], [x, y]],
        "pipe_size_in": 8,
        "hydrants": [{ "x": 0, "y": 0 }]
      }
    ]
  },
  "stormwater": {
    "ponds": [
      {
        "name": "Detention Pond 1",
        "outline": [[x, y], [x, y]],
        "volume_cf": 0,
        "surface_area_sf": 0
      }
    ]
  },
  "buildings": [
    {
      "lot_id": "Lot 1",
      "footprint": [[x, y], [x, y]],
      "height_ft": 25,
      "type": "residential",
      "stories": 2
    }
  ]
}

RULES:
- All coordinates in FEET relative to the site's local origin (bottom-left corner = 0,0)
- Use the scale bar to convert drawn dimensions to real feet
- Extract ALL lot boundaries visible on the plan
- Extract ALL road centerlines with station markers
- Extract ALL utility lines (sanitary, storm, water) with pipe sizes and manholes
- Include elevation data from contours if visible
- Include bearing/distance data from boundary survey if visible
- If coordinates can't be precisely determined, estimate from scale and relative position
- The output must be geometrically consistent — roads should connect, lots should tile properly`;
