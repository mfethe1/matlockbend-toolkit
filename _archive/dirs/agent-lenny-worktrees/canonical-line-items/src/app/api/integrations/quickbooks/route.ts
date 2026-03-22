/**
 * QuickBooks Integration API Routes
 *
 * GET  /api/integrations/quickbooks         — Check connection status
 * POST /api/integrations/quickbooks         — Create invoice from estimate
 * DELETE /api/integrations/quickbooks       — Disconnect QuickBooks
 */

import { NextRequest, NextResponse } from "next/server";
import { createClient } from "@/utils/supabase/server";
import {
  type QuickBooksConfig,
  type QuickBooksTokens,
  healthCheck,
  refreshQuickBooksToken,
  revokeQuickBooksToken,
  createInvoice,
  queryCustomers,
  queryItems,
  qboItemsToLineItems,
} from "@/lib/connectors/quickbooks";
import type { Estimate } from "@/types/estimate";

function getConfig(): QuickBooksConfig {
  const clientId = process.env.QBO_CLIENT_ID;
  const clientSecret = process.env.QBO_CLIENT_SECRET;
  const redirectUri = process.env.QBO_REDIRECT_URI;

  if (!clientId || !clientSecret || !redirectUri) {
    throw new Error("QuickBooks not configured. Set QBO_CLIENT_ID, QBO_CLIENT_SECRET, QBO_REDIRECT_URI.");
  }

  return {
    clientId,
    clientSecret,
    redirectUri,
    useSandbox: process.env.QBO_SANDBOX === "true",
  };
}

async function getTokens(supabase: any, userId: string): Promise<QuickBooksTokens | null> {
  const { data } = await supabase
    .from("integration_tokens")
    .select("*")
    .eq("user_id", userId)
    .eq("provider", "quickbooks")
    .single();

  if (!data) return null;

  return {
    accessToken: data.access_token,
    refreshToken: data.refresh_token,
    realmId: data.realm_id,
    expiresAt: new Date(data.expires_at).getTime(),
  };
}

async function ensureFreshTokens(
  supabase: any,
  userId: string,
  tokens: QuickBooksTokens,
  config: QuickBooksConfig
): Promise<QuickBooksTokens> {
  // Refresh if within 5 minutes of expiry
  if (tokens.expiresAt - Date.now() < 5 * 60 * 1000) {
    const fresh = await refreshQuickBooksToken(config, tokens);
    await supabase.from("integration_tokens").update({
      access_token: fresh.accessToken,
      refresh_token: fresh.refreshToken,
      expires_at: new Date(fresh.expiresAt).toISOString(),
      updated_at: new Date().toISOString(),
    }).eq("user_id", userId).eq("provider", "quickbooks");
    return fresh;
  }
  return tokens;
}

/**
 * GET — Check QuickBooks connection status.
 * Returns company name if connected, or disconnected status.
 */
export async function GET(req: NextRequest) {
  const supabase = await createClient();
  const { data: { user } } = await supabase.auth.getUser();
  if (!user) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });

  const tokens = await getTokens(supabase as any, user.id);
  if (!tokens) {
    return NextResponse.json({ connected: false });
  }

  try {
    const config = getConfig();
    const fresh = await ensureFreshTokens(supabase, user.id, tokens, config);
    const status = await healthCheck(fresh, config.useSandbox);
    return NextResponse.json({ connected: status.ok, company: status.company, realmId: fresh.realmId });
  } catch {
    return NextResponse.json({ connected: false, error: "Token expired or invalid" });
  }
}

/**
 * POST — Create an invoice or import items.
 *
 * Body:
 * - action: "create-invoice" | "import-items" | "list-customers"
 * - For create-invoice: { estimateId, customerId, dueDate?, memo? }
 * - For import-items: { filter? }
 * - For list-customers: { filter? }
 */
export async function POST(req: NextRequest) {
  const supabase = await createClient();
  const { data: { user } } = await supabase.auth.getUser();
  if (!user) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });

  const tokens = await getTokens(supabase as any, user.id);
  if (!tokens) {
    return NextResponse.json({ error: "QuickBooks not connected. Authorize first via /api/integrations/quickbooks/auth" }, { status: 400 });
  }

  let body: any;
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "Invalid JSON" }, { status: 400 });
  }

  const config = getConfig();
  const fresh = await ensureFreshTokens(supabase, user.id, tokens, config);
  const sandbox = config.useSandbox ?? false;

  switch (body.action) {
    case "create-invoice": {
      if (!body.estimateId || !body.customerId) {
        return NextResponse.json({ error: "Missing estimateId or customerId" }, { status: 400 });
      }

      const { data: estimate, error: fetchErr } = await (supabase as any)
        .from("estimates")
        .select("*")
        .eq("id", body.estimateId)
        .eq("user_id", user.id)
        .single();

      if (fetchErr || !estimate) {
        return NextResponse.json({ error: "Estimate not found" }, { status: 404 });
      }

      // Reconstruct Estimate object from DB
      const est: Estimate = {
        id: estimate.id,
        projectName: estimate.data?.projectName ?? estimate.project_name ?? "Untitled",
        createdAt: estimate.created_at,
        status: estimate.data?.status ?? "review",
        rooms: estimate.data?.rooms ?? [],
        lineItems: estimate.data?.lineItems ?? [],
        subtotal: estimate.data?.subtotal ?? 0,
        markup: estimate.data?.markup ?? 0,
        total: estimate.data?.total ?? 0,
        confidence: estimate.data?.confidence ?? 0,
        lowRange: estimate.data?.lowRange ?? 0,
        highRange: estimate.data?.highRange ?? 0,
        blueprintUrl: estimate.data?.blueprintUrl ?? "",
      };

      const invoice = await createInvoice(fresh, est, body.customerId, {
        dueDate: body.dueDate,
        memo: body.memo ?? `Estimate for ${est.projectName}`,
        useSandbox: sandbox,
      });

      console.log(`[QuickBooks] Invoice created: ${invoice.Id} for estimate ${body.estimateId}`);
      return NextResponse.json({
        success: true,
        invoiceId: invoice.Id,
        docNumber: invoice.DocNumber,
        total: invoice.TotalAmt,
      });
    }

    case "import-items": {
      const items = await queryItems(fresh, sandbox, body.filter);
      const lineItems = qboItemsToLineItems(items);
      return NextResponse.json({
        success: true,
        imported: lineItems.length,
        totalQBOItems: items.length,
        lineItems,
      });
    }

    case "list-customers": {
      const customers = await queryCustomers(fresh, sandbox, body.filter);
      return NextResponse.json({
        success: true,
        count: customers.length,
        customers: customers.map((c) => ({
          id: c.Id,
          name: c.DisplayName,
          company: c.CompanyName,
          email: c.PrimaryEmailAddr?.Address,
          phone: c.PrimaryPhone?.FreeFormNumber,
          active: c.Active,
        })),
      });
    }

    default:
      return NextResponse.json(
        { error: `Unknown action: ${body.action}. Supported: create-invoice, import-items, list-customers` },
        { status: 400 }
      );
  }
}

/**
 * DELETE — Disconnect QuickBooks (revoke tokens + delete from DB).
 */
export async function DELETE(req: NextRequest) {
  const supabase = await createClient();
  const { data: { user } } = await supabase.auth.getUser();
  if (!user) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });

  const tokens = await getTokens(supabase as any, user.id);
  if (!tokens) {
    return NextResponse.json({ connected: false, message: "Already disconnected" });
  }

  try {
    const config = getConfig();
    await revokeQuickBooksToken(config, tokens.refreshToken);
  } catch (err) {
    console.warn("[QuickBooks] Token revocation failed (may already be expired):", err);
  }

  await (supabase as any)
    .from("integration_tokens")
    .delete()
    .eq("user_id", user.id)
    .eq("provider", "quickbooks");

  return NextResponse.json({ success: true, message: "QuickBooks disconnected" });
}
