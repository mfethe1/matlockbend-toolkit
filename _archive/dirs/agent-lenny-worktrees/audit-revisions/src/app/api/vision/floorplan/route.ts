import { NextRequest, NextResponse } from "next/server";

/**
 * POST /api/vision/floorplan
 * 
 * Accepts a blueprint/floor plan image and returns:
 * 1. Detected rooms with boundaries
 * 2. Wall segments with measurements
 * 3. 3D wall data for the Three.js viewer
 * 
 * Phase 1: Uses Claude Vision to extract room layout + measurements
 * Phase 2: Will add DeepFloorplan segmentation model
 */
export async function POST(request: NextRequest) {
  try {
    const contentType = request.headers.get("content-type") || "";
    const isMultipart = contentType.includes("multipart/form-data");
    const isFormUrlEncoded = contentType.includes("application/x-www-form-urlencoded");

    if (!isMultipart && !isFormUrlEncoded) {
      return NextResponse.json(
        { error: "Unsupported content type. Use multipart/form-data or application/x-www-form-urlencoded." },
        { status: 415 }
      );
    }

    let formData: FormData;
    try {
      formData = await request.formData();
    } catch {
      return NextResponse.json(
        { error: "Invalid form data payload" },
        { status: 400 }
      );
    }

    const file = formData.get("file") as File | null;
    const imageUrl = formData.get("imageUrl") as string | null;

    if (!file && !imageUrl) {
      return NextResponse.json(
        { error: "Provide 'file' (upload) or 'imageUrl'" },
        { status: 400 }
      );
    }

    // Phase 1: Use Claude Vision to analyze the floor plan
    const { default: Anthropic } = await import("@anthropic-ai/sdk");
    const anthropic = new Anthropic({ apiKey: process.env.ANTHROPIC_API_KEY! });

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    let imageContent: any;

    if (file) {
      const buffer = Buffer.from(await file.arrayBuffer());
      const base64 = buffer.toString("base64");
      const mediaType = file.type as "image/jpeg" | "image/png" | "image/gif" | "image/webp";
      imageContent = {
        type: "image",
        source: { type: "base64", media_type: mediaType, data: base64 },
      };
    } else {
      imageContent = {
        type: "image",
        source: { type: "url", url: imageUrl! },
      };
    }

    const response = await anthropic.messages.create({
      model: "claude-sonnet-4-20250514",
      max_tokens: 4096,
      messages: [
        {
          role: "user",
          content: [
            imageContent,
            {
              type: "text",
              text: `Analyze this floor plan/blueprint image and extract the layout.

Return a JSON object with this exact structure:
{
  "rooms": [
    {
      "name": "Living Room",
      "position": [x, y],  // center position in meters from top-left corner
      "width": 6.0,        // meters
      "height": 5.0,       // meters  
      "area_sqft": 322
    }
  ],
  "walls": [
    {
      "start": [x1, y1],   // meters from origin
      "end": [x2, y2],     // meters from origin
      "height": 2.7,       // wall height in meters (default 2.7m / 9ft)
      "thickness": 0.15    // meters
    }
  ],
  "overall": {
    "width_ft": 50,
    "depth_ft": 30,
    "total_sqft": 1500,
    "stories": 1,
    "type": "residential"  // residential, commercial, civil
  }
}

Be as accurate as possible with dimensions. If dimensions are marked on the blueprint, use those exact values. If not, estimate from the image proportions.
Return ONLY the JSON, no other text.`,
            },
          ],
        },
      ],
    });

    const text = response.content[0].type === "text" ? response.content[0].text : "";
    
    // Extract JSON from response
    const jsonMatch = text.match(/\{[\s\S]*\}/);
    if (!jsonMatch) {
      return NextResponse.json(
        { error: "Could not extract floor plan data from image" },
        { status: 422 }
      );
    }

    const floorPlanData = JSON.parse(jsonMatch[0]);

    // Transform walls to 3D viewer format
    const walls3D = (floorPlanData.walls || []).map((w: { start: [number, number]; end: [number, number]; height?: number; thickness?: number }) => ({
      start: w.start,
      end: w.end,
      height: w.height || 2.7,
      thickness: w.thickness || 0.15,
      color: "#6B4226",
    }));

    const rooms3D = (floorPlanData.rooms || []).map((r: { position: [number, number]; name: string; area_sqft?: number }) => ({
      position: r.position,
      name: r.name,
      area: r.area_sqft,
    }));

    return NextResponse.json({
      success: true,
      floorPlan: floorPlanData,
      viewer3D: {
        walls: walls3D,
        rooms: rooms3D,
      },
      overall: floorPlanData.overall || {},
      method: "claude-vision",
    });
  } catch (error) {
    console.error("[Vision API] Floor plan error:", error);
    return NextResponse.json(
      { error: "Floor plan analysis failed" },
      { status: 500 }
    );
  }
}
