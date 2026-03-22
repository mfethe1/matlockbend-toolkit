import { NextRequest, NextResponse } from "next/server";
import { JobQueue, type JobType } from "@/lib/agent/worker";
import { createClient } from "@/utils/supabase/server";

async function getRequestUserId(request: NextRequest): Promise<string | null> {
  const mockMode = request.headers.get("x-agent-mock") === "1";
  if (mockMode) return "demo-user";

  const supabase = await createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();

  return user?.id ?? null;
}

/**
 * POST /api/agent/jobs — Submit a background job
 * GET /api/agent/jobs?id=xxx — Get job status
 */

export async function POST(request: NextRequest) {
  try {
    const { type, estimateId, input = {} } = await request.json();

    if (!type) {
      return NextResponse.json({ error: "type required" }, { status: 400 });
    }

    const validTypes: JobType[] = [
      "document_extraction",
      "full_validation",
      "price_check",
      "bid_deadline_alert",
      "price_change_alert",
      "historical_analysis",
      "sub_quote_intake",
      "rfi_generation",
      "estimate_comparison",
      "overnight_refinement",
    ];

    if (!validTypes.includes(type)) {
      return NextResponse.json(
        { error: `Invalid job type. Valid: ${validTypes.join(", ")}` },
        { status: 400 }
      );
    }

    const userId = await getRequestUserId(request);
    if (!userId) {
      return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
    }

    const jobId = await JobQueue.enqueue({
      type,
      userId,
      orgId: "default-org",
      estimateId,
      input,
    });

    return NextResponse.json({ jobId, status: "pending" });
  } catch (error) {
    console.error("[Jobs API] Error:", error);
    return NextResponse.json({ error: "Failed to enqueue job" }, { status: 500 });
  }
}

export async function GET(request: NextRequest) {
  const userId = await getRequestUserId(request);
  if (!userId) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  const jobId = request.nextUrl.searchParams.get("id");
  if (!jobId) {
    return NextResponse.json({ error: "id parameter required" }, { status: 400 });
  }

  const job = await JobQueue.getJob(jobId);
  if (!job || job.userId !== userId) {
    return NextResponse.json({ error: "Job not found" }, { status: 404 });
  }

  return NextResponse.json(job);
}
