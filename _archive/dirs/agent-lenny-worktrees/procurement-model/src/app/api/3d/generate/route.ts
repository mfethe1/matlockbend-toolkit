/**
 * /api/3d/generate — Generate a 3D model from an image
 *
 * Uses TripoSR (via Tripo3D API or fal.ai) to convert a single
 * construction photo into a 3D mesh (GLB format).
 *
 * Flow:
 *   1. Receive base64 image
 *   2. Send to Tripo3D/fal.ai API
 *   3. Return GLB model URL for Three.js viewer
 *
 * Cost: ~$0.10/model via Tripo3D, ~$0.05 via fal.ai
 */

import { NextRequest, NextResponse } from "next/server";
import { createClient } from "@/utils/supabase/server";

const TRIPO_API_KEY = process.env.TRIPO_API_KEY;
const FAL_API_KEY = process.env.FAL_KEY;

interface GenerateRequest {
  imageBase64?: string;
  imageUrl?: string;
  provider?: "tripo" | "fal"; // default: whatever key is available
}

// ── Tripo3D Provider ───────────────────────────────────────────────────────

async function generateViaTripo(imageBase64: string): Promise<{ modelUrl: string; taskId: string }> {
  if (!TRIPO_API_KEY) throw new Error("TRIPO_API_KEY not configured");

  // Step 1: Create task
  const createRes = await fetch("https://api.tripo3d.ai/v2/openapi/task", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${TRIPO_API_KEY}`,
    },
    body: JSON.stringify({
      type: "image_to_model",
      file: {
        type: "png",
        data: imageBase64,
      },
    }),
  });

  if (!createRes.ok) {
    throw new Error(`Tripo API error: ${createRes.status}`);
  }

  const createData = await createRes.json();
  const taskId = createData.data?.task_id;
  if (!taskId) throw new Error("No task ID returned");

  // Step 2: Poll for completion (max 60s)
  for (let i = 0; i < 30; i++) {
    await new Promise((r) => setTimeout(r, 2000));

    const statusRes = await fetch(
      `https://api.tripo3d.ai/v2/openapi/task/${taskId}`,
      {
        headers: { Authorization: `Bearer ${TRIPO_API_KEY}` },
      }
    );

    const statusData = await statusRes.json();
    const status = statusData.data?.status;

    if (status === "success") {
      return {
        modelUrl: statusData.data?.output?.model ?? "",
        taskId,
      };
    }

    if (status === "failed") {
      throw new Error("3D generation failed");
    }
  }

  throw new Error("3D generation timed out");
}

// ── fal.ai Provider ────────────────────────────────────────────────────────

async function generateViaFal(imageUrl: string): Promise<{ modelUrl: string; taskId: string }> {
  if (!FAL_API_KEY) throw new Error("FAL_KEY not configured");

  const res = await fetch("https://fal.run/fal-ai/triposr", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Key ${FAL_API_KEY}`,
    },
    body: JSON.stringify({
      image_url: imageUrl,
      output_format: "glb",
      do_remove_background: true,
      foreground_ratio: 0.85,
    }),
  });

  if (!res.ok) {
    throw new Error(`fal.ai API error: ${res.status}`);
  }

  const data = await res.json();

  return {
    modelUrl: data.model_mesh?.url ?? "",
    taskId: data.request_id ?? "fal",
  };
}

// ── Route Handler ──────────────────────────────────────────────────────────

export async function POST(request: NextRequest) {
  try {
    const supabase = await createClient();
    const {
      data: { user },
      error: authError,
    } = await supabase.auth.getUser();

    if (authError || !user) {
      return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
    }

    const body: GenerateRequest = await request.json();

    if (!body.imageBase64 && !body.imageUrl) {
      return NextResponse.json(
        { error: "imageBase64 or imageUrl required" },
        { status: 400 }
      );
    }

    // Select provider
    const provider = body.provider ??
      (TRIPO_API_KEY ? "tripo" : FAL_API_KEY ? "fal" : null);

    if (!provider) {
      return NextResponse.json(
        {
          error: "No 3D generation provider configured",
          hint: "Set TRIPO_API_KEY or FAL_KEY in environment variables",
        },
        { status: 503 }
      );
    }

    let result: { modelUrl: string; taskId: string };

    if (provider === "tripo" && body.imageBase64) {
      result = await generateViaTripo(body.imageBase64);
    } else if (provider === "fal" && body.imageUrl) {
      result = await generateViaFal(body.imageUrl);
    } else {
      return NextResponse.json(
        { error: "Invalid provider/input combination" },
        { status: 400 }
      );
    }

    return NextResponse.json({
      modelUrl: result.modelUrl,
      taskId: result.taskId,
      provider,
      format: "glb",
    });
  } catch (error) {
    console.error("[3D Generate] Error:", error);
    return NextResponse.json(
      {
        error: "3D generation failed",
        detail: error instanceof Error ? error.message : "Unknown error",
      },
      { status: 500 }
    );
  }
}
