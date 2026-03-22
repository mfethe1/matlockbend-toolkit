import { NextRequest, NextResponse } from "next/server";

export const dynamic = "force-dynamic";
export const maxDuration = 120;

/**
 * POST /api/vision/image-to-3d
 * 
 * Takes an uploaded construction image (photo of foundation, slab, trench,
 * structure, etc.) and:
 * 1. Extracts dimensions and geometry via Claude Vision
 * 2. Calculates volumes (concrete CY, earthwork CY, etc.)
 * 3. Returns a Three.js-ready 3D scene with the objects
 * 
 * Input: { imageBase64, mimeType } or { imageUrl }
 * Output: { objects, volumes, calculations, scene }
 */
export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const { imageBase64, mimeType, imageUrl } = body;

    if (!imageBase64 && !imageUrl) {
      return NextResponse.json({ error: "Provide imageBase64+mimeType or imageUrl" }, { status: 400 });
    }

    const { default: Anthropic } = await import("@anthropic-ai/sdk");
    const anthropic = new Anthropic({ apiKey: process.env.ANTHROPIC_API_KEY! });

    // Build content with image
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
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
    }

    content.push({
      type: "text",
      text: EXTRACTION_PROMPT,
    });

    const msg = await anthropic.messages.create({
      model: "claude-sonnet-4-6",
      max_tokens: 8192,
      messages: [{ role: "user", content }],
    });

    const text = msg.content[0].type === "text" ? msg.content[0].text : "";

    // Parse JSON with repair
    const jsonMatch = text.match(/```(?:json)?\s*([\s\S]*?)```/) || text.match(/(\{[\s\S]*\})/);
    if (!jsonMatch) {
      return NextResponse.json({ error: "Could not extract geometry from image" }, { status: 500 });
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

    // Generate 3D scene objects from the extracted geometry
    const sceneObjects = generateSceneFromGeometry(parsed);

    return NextResponse.json({
      ...parsed,
      scene: sceneObjects.scene,
      threeObjects: sceneObjects.objects,
    });
  } catch (error) {
    console.error("[Image-to-3D] Error:", error);
    return NextResponse.json(
      { error: error instanceof Error ? error.message : "3D extraction failed" },
      { status: 500 }
    );
  }
}

interface ExtractedObject {
  name: string;
  type: string;
  shape: string;
  dimensions: {
    length_ft?: number;
    width_ft?: number;
    height_ft?: number;
    depth_ft?: number;
    diameter_ft?: number;
    thickness_ft?: number;
    radius_ft?: number;
  };
  material: string;
  position?: { x: number; y: number; z: number };
}

function generateSceneFromGeometry(parsed: {
  objects: ExtractedObject[];
  volumes: Record<string, unknown>;
}) {
  const objects: {
    id: string;
    label: string;
    geometry: { shape: string; position: number[]; dimensions: Record<string, number>; rotation: number[] };
    material: { color: string; opacity: number; metalness: number; wireframe: boolean };
    data: Record<string, unknown>;
  }[] = [];

  let offsetX = 0;
  const spacing = 5;

  const typeColors: Record<string, string> = {
    foundation: "#6b7280",
    slab: "#9ca3af",
    footing: "#78716c",
    wall: "#a3a3a3",
    column: "#d4d4d4",
    beam: "#92400e",
    trench: "#44301a",
    pipe: "#3b82f6",
    curb: "#4b5563",
    sidewalk: "#d1d5db",
    retaining_wall: "#78716c",
    pad: "#9ca3af",
    excavation: "#854d0e",
    backfill: "#a16207",
    default: "#6366f1",
  };

  for (const [idx, obj] of (parsed.objects || []).entries()) {
    const dims = obj.dimensions || {};
    const l = dims.length_ft || dims.diameter_ft || 10;
    const w = dims.width_ft || dims.diameter_ft || l;
    const h = dims.height_ft || dims.depth_ft || dims.thickness_ft || 1;

    const shape = dims.diameter_ft ? "cylinder" : "box";
    const color = typeColors[obj.type?.toLowerCase()] || typeColors.default;

    const posX = obj.position?.x ?? offsetX;
    const posY = obj.position?.y ?? h / 2;
    const posZ = obj.position?.z ?? 0;

    objects.push({
      id: `obj-${idx}`,
      label: obj.name,
      geometry: {
        shape,
        position: [posX, posY, posZ],
        dimensions: {
          length: l,
          width: w,
          height: h,
          ...(dims.diameter_ft ? { radius: dims.diameter_ft / 2 } : {}),
        },
        rotation: [0, 0, 0],
      },
      material: {
        color,
        opacity: 0.85,
        metalness: 0.2,
        wireframe: false,
      },
      data: {
        name: obj.name,
        type: obj.type,
        material: obj.material,
        dimensions: dims,
      },
    });

    offsetX += l + spacing;
  }

  const sceneWidth = Math.max(100, offsetX + 20);

  return {
    scene: {
      width_ft: sceneWidth,
      depth_ft: 100,
      grid_spacing_ft: 10,
    },
    objects,
  };
}

const EXTRACTION_PROMPT = `You are a construction geometry extraction expert. Analyze this construction image and extract ALL visible structural elements with precise dimensions.

For each object you can identify (foundations, slabs, footings, walls, columns, beams, trenches, pipes, curbs, sidewalks, pads, retaining walls, excavations), provide:

Return ONLY valid JSON:
{
  "project_description": "Brief description of what's in the image",
  "image_type": "foundation_pour|slab|excavation|structure|site_photo|blueprint|other",
  "scale_reference": "How dimensions were estimated (e.g., 'standard CMU block = 16 inches', 'worker height ~6ft', 'tape measure visible')",
  
  "objects": [
    {
      "name": "Foundation Footing - North Wall",
      "type": "footing",
      "shape": "rectangular_prism",
      "dimensions": {
        "length_ft": 40,
        "width_ft": 2,
        "depth_ft": 1.5,
        "thickness_ft": null
      },
      "material": "concrete_3000psi",
      "reinforcement": "4 #5 bars continuous",
      "notes": "Stepped footing visible at east end"
    }
  ],

  "volumes": {
    "concrete_cy": {
      "total": 0,
      "breakdown": [
        { "element": "Foundation Footing", "volume_cf": 120, "volume_cy": 4.44, "mix": "3000 PSI" }
      ],
      "waste_factor": 1.05,
      "adjusted_total_cy": 0,
      "cost_per_cy": 185,
      "total_cost": 0
    },
    "earthwork_cy": {
      "excavation_cy": 0,
      "backfill_cy": 0,
      "net_export_cy": 0,
      "cost_per_cy_excavation": 12,
      "cost_per_cy_backfill": 8,
      "total_cost": 0
    },
    "formwork_sf": {
      "total_sf": 0,
      "cost_per_sf": 8.50,
      "total_cost": 0
    },
    "rebar_tons": {
      "total_lbs": 0,
      "total_tons": 0,
      "cost_per_ton": 1200,
      "total_cost": 0
    }
  },

  "calculations": [
    {
      "name": "Foundation Footing Volume",
      "formula": "L × W × D = 40ft × 2ft × 1.5ft = 120 CF = 4.44 CY",
      "result": "4.44 CY",
      "result_value": 4.44,
      "unit": "CY"
    }
  ],

  "summary": {
    "total_concrete_cy": 0,
    "total_concrete_cost": 0,
    "total_earthwork_cy": 0,
    "total_earthwork_cost": 0,
    "total_formwork_sf": 0,
    "total_formwork_cost": 0,
    "total_rebar_tons": 0,
    "total_rebar_cost": 0,
    "grand_total_cost": 0
  }
}

RULES:
- Estimate ALL dimensions in FEET from visual cues (worker height ~6ft, CMU block = 16", standard forms = 2ft/4ft/8ft)
- Calculate volumes in CUBIC FEET first, then convert to CUBIC YARDS (÷ 27)
- Include 5% waste factor on concrete
- Use 2025 Midwest pricing: concrete $185/CY, excavation $12/CY, backfill $8/CY, formwork $8.50/SF, rebar $1,200/ton
- Show your work in the calculations array
- If you can see rebar, estimate pounds from bar size and spacing
- If you can see formwork/forms, estimate total square footage
- Be as precise as possible — this is for a construction bid`;
