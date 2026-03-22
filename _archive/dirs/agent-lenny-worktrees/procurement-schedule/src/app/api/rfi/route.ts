import { NextRequest, NextResponse } from "next/server";
import { createClient } from "@/utils/supabase/server";

interface RfiRequestBody {
  conflict_type: string;
  item_description: string;
  blueprint_ref: string;
  spec_ref: string;
  project_name: string;
}

function generateSpecContradictionBody(
  rfiNumber: string,
  body: RfiRequestBody
): string {
  return `RE: ${rfiNumber} — Concrete Mix Design Conflict
Project: ${body.project_name}

Dear Project Architect,

During our review of the construction documents for ${body.project_name}, we have identified a discrepancy between the structural drawings and the project specifications that requires clarification before we can proceed with concrete placement operations.

The structural drawings (${body.blueprint_ref}) indicate a minimum compressive strength requirement of 3,000 PSI at 28 days for the cast-in-place concrete referenced in ${body.item_description}. However, the project specifications (${body.spec_ref}) call for a minimum compressive strength of 4,000 PSI at 28 days for the same concrete application.

This 1,000 PSI variance has direct implications on our concrete mix design, material procurement, and cost. A 4,000 PSI mix design typically requires a higher cement content, potentially different aggregate gradations, and may necessitate the use of supplementary cementitious materials or chemical admixtures that were not included in our original bid pricing.

Additionally, the higher-strength mix may affect our placement and finishing schedule, as 4,000 PSI concrete often exhibits different workability characteristics and may require modified curing procedures per ACI 301 and ACI 308 standards.

We respectfully request that the design team review both documents and issue a formal clarification or revision indicating which compressive strength requirement governs for this scope of work. If the 4,000 PSI specification is confirmed as the design intent, we will need to submit a revised mix design for approval and may need to address the associated cost and schedule impacts through the appropriate change order process.

Please advise at your earliest convenience, as concrete placement for the affected areas is currently scheduled to begin within the next two weeks. Any delay in resolving this conflict may impact the critical path of the project schedule.

Respectfully,
General Contractor — Field Engineering Division`;
}

function generateNicRiskBody(
  rfiNumber: string,
  body: RfiRequestBody
): string {
  return `RE: ${rfiNumber} — Scope Boundary Clarification Request
Project: ${body.project_name}

Dear Project Architect,

We are writing to formally request clarification regarding scope boundaries and contractual responsibility for ${body.item_description} as referenced in the project documents (${body.blueprint_ref}, ${body.spec_ref}).

During our detailed review of the contract documents for ${body.project_name}, we identified language that appears to exclude or limit the scope of work related to the item described above. The documents contain references suggesting that this work may fall under "Not in Contract" (NIC), "By Others," or similar exclusionary designations. However, the drawings and specifications do not clearly delineate which party is responsible for furnishing and installing the materials and labor required to complete this work.

This ambiguity presents a significant risk to the project for several reasons. First, if no trade contractor has included this scope in their bid, the work may remain unassigned, creating a gap that could delay downstream activities. Second, if the scope is intended to be an owner-furnished or owner-installed item, we need to coordinate delivery schedules and staging requirements well in advance to avoid conflicts with our construction sequence. Third, if the exclusionary language was included in error and this work is in fact part of the general contract scope, we need to allocate resources and procure materials promptly.

We respectfully request that the design team provide written clarification on the following points: (1) Is this scope of work included in the general contract, and if so, under which division of work? (2) If excluded, which party is responsible for procurement, delivery, installation, and warranty? (3) Are there any interim measures or temporary provisions required to maintain project continuity until the permanent work is completed?

Your prompt response will allow us to properly plan our work sequence and avoid potential schedule impacts or cost exposures related to this unresolved scope item.

Respectfully,
General Contractor — Project Management Division`;
}

export async function POST(request: NextRequest) {
  try {
    const supabase = await createClient();
    const { data: { user }, error: authError } = await supabase.auth.getUser();

    if (authError || !user) {
      return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
    }

    const body: RfiRequestBody = await request.json();

    const { conflict_type, item_description, blueprint_ref, spec_ref, project_name } = body;

    if (!conflict_type || !item_description || !blueprint_ref || !spec_ref || !project_name) {
      return NextResponse.json(
        { error: "Missing required fields: conflict_type, item_description, blueprint_ref, spec_ref, project_name" },
        { status: 400 }
      );
    }

    const rfiNumber = `RFI-${Date.now().toString().slice(-6)}`;

    let subject: string;
    let rfiBody: string;

    switch (conflict_type) {
      case "SPEC_CONTRADICTION":
        subject = `${rfiNumber}: Concrete Mix Design Specification Conflict — ${project_name}`;
        rfiBody = generateSpecContradictionBody(rfiNumber, body);
        break;
      case "NIC_RISK":
        subject = `${rfiNumber}: Scope Boundary & NIC Clarification — ${project_name}`;
        rfiBody = generateNicRiskBody(rfiNumber, body);
        break;
      default:
        return NextResponse.json(
          { error: `Unsupported conflict_type: ${conflict_type}. Supported types: SPEC_CONTRADICTION, NIC_RISK` },
          { status: 400 }
        );
    }

    return NextResponse.json({
      rfi_number: rfiNumber,
      to: "Project Architect",
      subject,
      body: rfiBody,
      generated_at: new Date().toISOString(),
    });
  } catch (error) {
    console.error("[RFI Generator]", error);
    return NextResponse.json(
      { error: "Failed to generate RFI" },
      { status: 500 }
    );
  }
}
