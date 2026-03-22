import { NextRequest, NextResponse } from "next/server";
import { validate3DModelConsistency } from "@/lib/3d/qa-gate";

export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const result = validate3DModelConsistency({
      estimate: body?.estimate,
      model: body?.model,
    });

    return NextResponse.json(result);
  } catch (error) {
    console.error("[3D QA] Error:", error);
    return NextResponse.json(
      {
        error: error instanceof Error ? error.message : "Failed to run 3D QA gate",
      },
      { status: 400 }
    );
  }
}
