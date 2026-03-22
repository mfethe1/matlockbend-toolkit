import { NextRequest, NextResponse } from "next/server";
import { generateProposal, formatProposalAsHtml } from "@/lib/proposal-engine";
import { mapEstimateRecord } from "@/lib/estimate-storage";
import { requireEstimateAccess } from "@/lib/auth-utils";
import { isEstimateApproved } from "@/lib/estimate-governance";

export const dynamic = "force-dynamic";

export async function GET(
  request: NextRequest,
  { params }: { params: Promise<{ id: string }> }
) {
  try {
    const { id } = await params;

    const shareToken = request.headers.get("x-share-token")?.trim();
    const authCheck = await requireEstimateAccess(id, shareToken);

    if (!authCheck.authorized) {
      return NextResponse.json(
        { error: authCheck.error },
        { status: authCheck.status || 401 }
      );
    }

    const data = authCheck.data;
    if (!data) {
      return NextResponse.json({ error: "Estimate not found" }, { status: 404 });
    }

    const approved = await isEstimateApproved(id);
    if (!approved) {
      return NextResponse.json({ error: "Estimate must be approved before export" }, { status: 403 });
    }

    // 2. Map to Estimate object
    const estimate = mapEstimateRecord(data);

    if (!estimate) {
      return NextResponse.json({ error: "Failed to parse estimate" }, { status: 500 });
    }

    // 3. Generate Proposal
    const proposal = generateProposal(estimate);
    
    // 4. Return based on format
    const format = request.nextUrl.searchParams.get("format") || "json";

    if (format === "html") {
      const html = formatProposalAsHtml(proposal);
      return new NextResponse(html, {
        headers: { "Content-Type": "text/html" },
      });
    }

    return NextResponse.json(proposal);
  } catch (error) {
    console.error("[Proposal API] Error:", error);
    return NextResponse.json({ error: "Internal server error" }, { status: 500 });
  }
}
