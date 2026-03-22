import { NextRequest, NextResponse } from "next/server";

export const dynamic = "force-dynamic";
export const maxDuration = 120;

/**
 * POST /api/3d/image-to-model
 *
 * Takes a construction site photo and generates a 3D GLB model using Tripo3D v2.5 via fal.ai.
 * Then calculates bounding-box volume and estimates concrete/material volumes.
 *
 * Input: { imageUrl: string } or { imageBase64: string, mimeType: string }
 * Output: { modelUrl, volumes, estimatedMaterials, metadata }
 */
export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const { imageUrl, imageBase64, mimeType, scaleHint } = body;

    const falKey = process.env.FAL_KEY || process.env.FAL_API_KEY;
    if (!falKey) {
      return NextResponse.json({ error: "FAL_KEY not configured" }, { status: 500 });
    }

    // If base64, upload to fal storage first
    let inputImageUrl = imageUrl;
    if (!inputImageUrl && imageBase64) {
      // Upload via fal storage
      const uploadRes = await fetch("https://fal.run/fal-ai/any-llm/storage", {
        method: "POST",
        headers: {
          Authorization: `Key ${falKey}`,
          "Content-Type": mimeType || "image/jpeg",
        },
        body: Buffer.from(imageBase64, "base64"),
      });
      if (uploadRes.ok) {
        const uploadData = await uploadRes.json();
        inputImageUrl = uploadData.url;
      }
    }

    if (!inputImageUrl) {
      return NextResponse.json({ error: "Provide imageUrl or imageBase64" }, { status: 400 });
    }

    // Call Tripo3D v2.5 image-to-3D via fal.ai
    const tripoRes = await fetch("https://queue.fal.run/tripo/v2.5/image-to-3d", {
      method: "POST",
      headers: {
        Authorization: `Key ${falKey}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        image_url: inputImageUrl,
        output_format: "glb",
        // Higher quality for construction accuracy
        foreground_ratio: 0.9,
        remove_background: true,
      }),
    });

    if (!tripoRes.ok) {
      const errText = await tripoRes.text();
      console.error("[Image-to-3D] Tripo queue error:", tripoRes.status, errText);
      return NextResponse.json({ error: `Tripo3D error: ${tripoRes.status}` }, { status: 502 });
    }

    const queueData = await tripoRes.json();
    const requestId = queueData.request_id;

    if (!requestId) {
      return NextResponse.json({ error: "No request_id from Tripo3D" }, { status: 502 });
    }

    // Poll for completion (max 90s)
    let result: any = null;
    const startTime = Date.now();
    while (Date.now() - startTime < 90000) {
      await new Promise(r => setTimeout(r, 3000));

      const statusRes = await fetch(`https://queue.fal.run/tripo/v2.5/image-to-3d/requests/${requestId}/status`, {
        headers: { Authorization: `Key ${falKey}` },
      });

      if (!statusRes.ok) continue;
      const statusData = await statusRes.json();

      if (statusData.status === "COMPLETED") {
        // Get result
        const resultRes = await fetch(`https://queue.fal.run/tripo/v2.5/image-to-3d/requests/${requestId}`, {
          headers: { Authorization: `Key ${falKey}` },
        });
        if (resultRes.ok) {
          result = await resultRes.json();
        }
        break;
      } else if (statusData.status === "FAILED") {
        return NextResponse.json({ error: "3D generation failed" }, { status: 500 });
      }
    }

    if (!result) {
      return NextResponse.json({ error: "3D generation timed out" }, { status: 504 });
    }

    // Extract model URL
    const modelUrl = result.model_mesh?.url || result.output?.model_mesh?.url || result.glb?.url || null;

    // Estimate volume from model metadata or bounding box
    // Tripo returns normalized models; we use scaleHint to convert to real-world units
    const realWorldScale = scaleHint || 1; // feet per unit
    const boundingBox = result.model_mesh?.bounding_box || result.output?.bounding_box || null;

    let volumeCuFt = 0;
    let dimensions = { width: 0, height: 0, depth: 0 };

    if (boundingBox) {
      dimensions = {
        width: (boundingBox.max[0] - boundingBox.min[0]) * realWorldScale,
        height: (boundingBox.max[1] - boundingBox.min[1]) * realWorldScale,
        depth: (boundingBox.max[2] - boundingBox.min[2]) * realWorldScale,
      };
      volumeCuFt = dimensions.width * dimensions.height * dimensions.depth;
    }

    // Construction material estimates based on volume
    const volumeCuYd = volumeCuFt / 27;
    const concreteEstimate = {
      volume_cf: volumeCuFt,
      volume_cy: volumeCuYd,
      estimated_cost: volumeCuYd * 185, // ~$185/CY delivered & placed
      weight_tons: volumeCuYd * 2, // ~2 tons/CY
    };

    const rebarEstimate = {
      weight_lbs: volumeCuYd * 150, // ~150 lbs rebar per CY concrete
      estimated_cost: volumeCuYd * 150 * 0.85, // ~$0.85/lb installed
    };

    const formworkEstimate = {
      area_sf: (dimensions.width * dimensions.height * 2 + dimensions.depth * dimensions.height * 2),
      estimated_cost: (dimensions.width * dimensions.height * 2 + dimensions.depth * dimensions.height * 2) * 12, // ~$12/SF
    };

    return NextResponse.json({
      modelUrl,
      requestId,
      dimensions,
      volumes: {
        bounding_box_cf: volumeCuFt,
        bounding_box_cy: volumeCuYd,
      },
      estimatedMaterials: {
        concrete: concreteEstimate,
        rebar: rebarEstimate,
        formwork: formworkEstimate,
        total_estimated_cost: concreteEstimate.estimated_cost + rebarEstimate.estimated_cost + formworkEstimate.estimated_cost,
      },
      metadata: {
        model: "tripo3d-v2.5",
        provider: "fal.ai",
        format: "glb",
        scaleHint: realWorldScale,
        note: "Set scaleHint to real-world feet-per-unit for accurate volume calculations",
      },
    });
  } catch (error) {
    console.error("[Image-to-3D] Error:", error);
    return NextResponse.json(
      { error: error instanceof Error ? error.message : "3D generation failed" },
      { status: 500 }
    );
  }
}
