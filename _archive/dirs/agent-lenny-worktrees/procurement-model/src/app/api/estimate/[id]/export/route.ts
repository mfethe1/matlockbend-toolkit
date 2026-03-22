import { NextRequest, NextResponse } from "next/server";
import { normalizeEstimateView, requireEstimateAccess } from "@/lib/auth-utils";
import { isEstimateApproved } from "@/lib/estimate-governance";

interface RouteParams {
  params: Promise<{ id: string }>;
}

interface LineItem {
  description: string;
  quantity: number;
  unit: string;
  unitCost: number;
  totalCost: number;
  category?: string;
}

interface MarkupConfig {
  overhead: number;
  profit: number;
  bond_insurance: number;
  contingency: number;
  mobilization: number;
  distributeEvenly: boolean;
}

function fmtCurrency(n: number): string {
  return `$${Math.round(n).toLocaleString("en-US")}`;
}

export async function GET(request: NextRequest, { params }: RouteParams) {
  const { id } = await params;
  const { searchParams } = new URL(request.url);
  const requestedView = normalizeEstimateView(searchParams.get("view") || "contractor");
  const format = searchParams.get("format") || "csv";

  const shareTokenFromQuery = searchParams.get("shareToken")?.trim();
  const shareTokenFromHeader = request.headers.get("x-share-token")?.trim();
  const shareToken = shareTokenFromQuery || shareTokenFromHeader || null;

  const authCheck = await requireEstimateAccess(id, shareToken, requestedView);

  if (!authCheck.authorized) {
    return NextResponse.json({ error: authCheck.error }, { status: authCheck.status || 401 });
  }

  const view = authCheck.effectiveView || requestedView;
  const data = authCheck.data;

  if (!data) {
    return NextResponse.json({ error: "Estimate not found" }, { status: 404 });
  }

  const approved = await isEstimateApproved(id);
  if (!approved) {
    return NextResponse.json({ error: "Estimate must be approved before export" }, { status: 403 });
  }

  let estData = data.data as Record<string, unknown>;
  if (typeof estData === "string") {
    estData = JSON.parse(estData);
  }

  const projectName = (data.project_name || estData.projectName || "Untitled") as string;
  const lineItems = (estData.line_items || estData.lineItems || []) as LineItem[];
  const subtotal = lineItems.reduce((s, i) => s + (i.totalCost || 0), 0);

  const markupConfig: MarkupConfig = (estData.markupConfig as MarkupConfig) || {
    overhead: 10,
    profit: 10,
    bond_insurance: 2.5,
    contingency: 5,
    mobilization: 5,
    distributeEvenly: false,
  };

  const totalMarkupPct =
    markupConfig.overhead +
    markupConfig.profit +
    markupConfig.bond_insurance +
    markupConfig.contingency +
    markupConfig.mobilization;
  const markupMultiplier = 1 + totalMarkupPct / 100;

  if (format === "csv") {
    const rows: string[] = [];

    rows.push(`"${projectName}"`);
    rows.push(
      `"Generated: ${new Date().toLocaleDateString("en-US", {
        year: "numeric",
        month: "long",
        day: "numeric",
      })}"`,
    );
    rows.push(`"View: ${view === "contractor" ? "Contractor (Internal)" : "Customer"}"`);
    rows.push("");

    if (view === "contractor") {
      rows.push('"Description","Qty","Unit","Base Unit Cost","Base Total","Markup %","Sell Unit Price","Sell Total","Profit"');

      for (const item of lineItems) {
        const sellUnit = item.unitCost * markupMultiplier;
        const sellTotal = Math.round(item.totalCost * markupMultiplier);
        const profit = sellTotal - item.totalCost;
        rows.push(
          `"${item.description.replace(/"/g, '""')}",` +
            `${item.quantity},` +
            `"${item.unit}",` +
            `${item.unitCost.toFixed(2)},` +
            `${item.totalCost.toFixed(0)},` +
            `${totalMarkupPct.toFixed(1)}%,` +
            `${sellUnit.toFixed(2)},` +
            `${sellTotal},` +
            `${profit}`,
        );
      }

      rows.push("");
      rows.push(`"SUBTOTAL (Base Cost)",,,,${fmtCurrency(subtotal)},,,,`);
      rows.push(`"Overhead (${markupConfig.overhead}%)",,,,${fmtCurrency((subtotal * markupConfig.overhead) / 100)},,,,`);
      rows.push(`"Profit (${markupConfig.profit}%)",,,,${fmtCurrency((subtotal * markupConfig.profit) / 100)},,,,`);
      rows.push(`"Bond & Insurance (${markupConfig.bond_insurance}%)",,,,${fmtCurrency((subtotal * markupConfig.bond_insurance) / 100)},,,,`);
      rows.push(`"Contingency (${markupConfig.contingency}%)",,,,${fmtCurrency((subtotal * markupConfig.contingency) / 100)},,,,`);
      rows.push(`"Mobilization (${markupConfig.mobilization}%)",,,,${fmtCurrency((subtotal * markupConfig.mobilization) / 100)},,,,`);
      rows.push("");
      rows.push(`"TOTAL REVENUE",,,,${fmtCurrency(Math.round(subtotal * markupMultiplier))},,,,`);
      rows.push(`"GROSS PROFIT",,,,${fmtCurrency(Math.round((subtotal * totalMarkupPct) / 100))},,,,`);
      rows.push(`"MARGIN",,,,${((totalMarkupPct / (100 + totalMarkupPct)) * 100).toFixed(1)}%,,,,`);
    } else {
      rows.push('"Description","Qty","Unit","Unit Price","Total"');

      for (const item of lineItems) {
        const sellUnit = item.unitCost * markupMultiplier;
        const sellTotal = Math.round(item.totalCost * markupMultiplier);
        rows.push(
          `"${item.description.replace(/"/g, '""')}",` +
            `${item.quantity},` +
            `"${item.unit}",` +
            `${sellUnit.toFixed(2)},` +
            `${sellTotal}`,
        );
      }

      rows.push("");
      rows.push(`"TOTAL ESTIMATE",,,,${fmtCurrency(Math.round(subtotal * markupMultiplier))}`);
    }

    const csv = rows.join("\n");
    const filename = `${projectName
      .replace(/[^a-zA-Z0-9 ]/g, "")
      .replace(/\s+/g, "_")}_${view}_${new Date().toISOString().split("T")[0]}.csv`;

    return new NextResponse(csv, {
      headers: {
        "Content-Type": "text/csv",
        "Content-Disposition": `attachment; filename="${filename}"`,
      },
    });
  }

  return NextResponse.json({
    projectName,
    view,
    subtotal,
    markupConfig,
    totalMarkupPct,
    sellPrice: Math.round(subtotal * markupMultiplier),
    grossProfit: Math.round((subtotal * totalMarkupPct) / 100),
    margin: ((totalMarkupPct / (100 + totalMarkupPct)) * 100).toFixed(1) + "%",
    lineItems: lineItems.map((item) => ({
      description: item.description,
      quantity: item.quantity,
      unit: item.unit,
      baseCost: item.unitCost,
      baseTotal: item.totalCost,
      sellPrice: parseFloat((item.unitCost * markupMultiplier).toFixed(2)),
      sellTotal: Math.round(item.totalCost * markupMultiplier),
      profit: Math.round((item.totalCost * totalMarkupPct) / 100),
      category: item.category,
    })),
  });
}
