/**
 * /api/3d/scene — Generate 3D scene data from an estimate
 *
 * Returns a SceneDefinition JSON that the Three.js viewer can render.
 */

import { NextRequest, NextResponse } from "next/server";
import { adminDb } from "@/lib/db";
import { createClient } from "@/utils/supabase/server";
import { generateScene } from "@/lib/3d/scene-generator";

export async function GET(request: NextRequest) {
  const { searchParams } = new URL(request.url);
  const estimateId = searchParams.get("estimateId");

  if (!estimateId) {
    return NextResponse.json(
      { error: "estimateId query parameter required" },
      { status: 400 }
    );
  }

  if (!adminDb) {
    return NextResponse.json({ error: "Database not configured" }, { status: 503 });
  }

  const supabase = await createClient();
  const {
    data: { user },
    error: authError,
  } = await supabase.auth.getUser();

  if (authError || !user) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  try {
    const { data: estimate, error: estimateError } = await adminDb
      .from("estimates")
      .select("id, data")
      .eq("id", estimateId)
      .eq("user_id", user.id)
      .single();

    if (estimateError || !estimate?.data) {
      return NextResponse.json(
        { error: "Estimate not found" },
        { status: 404 }
      );
    }

    const scene = generateScene(estimate.data);

    return NextResponse.json({
      scene,
      estimateId,
      generatedAt: new Date().toISOString(),
    });
  } catch (error) {
    console.error("[3D Scene] Error:", error);
    return NextResponse.json(
      { error: "Failed to generate 3D scene" },
      { status: 500 }
    );
  }
}
