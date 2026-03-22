/**
 * GET /api/integrations/quickbooks/auth/callback
 *
 * OAuth 2.0 callback from Intuit.
 * Exchanges the authorization code for tokens and stores them.
 */

import { NextRequest, NextResponse } from "next/server";
import { createClient } from "@/utils/supabase/server";
import { exchangeQuickBooksCode } from "@/lib/connectors/quickbooks";

export async function GET(req: NextRequest) {
  const supabase = await createClient();
  const { data: { user } } = await supabase.auth.getUser();
  if (!user) {
    return NextResponse.redirect(new URL("/login?error=unauthorized", req.url));
  }

  const code = req.nextUrl.searchParams.get("code");
  const state = req.nextUrl.searchParams.get("state");
  const realmId = req.nextUrl.searchParams.get("realmId");
  const error = req.nextUrl.searchParams.get("error");

  if (error) {
    console.error(`[QuickBooks] OAuth error: ${error}`);
    return NextResponse.redirect(
      new URL(`/settings/integrations?error=${encodeURIComponent(error)}`, req.url)
    );
  }

  if (!code || !realmId || !state) {
    return NextResponse.redirect(
      new URL("/settings/integrations?error=missing_params", req.url)
    );
  }

  // Validate CSRF state
  const { data: stateRecord } = await supabase
    .from("integration_states")
    .select("state")
    .eq("user_id", user.id)
    .eq("provider", "quickbooks")
    .single();

  if (!stateRecord || stateRecord.state !== state) {
    return NextResponse.redirect(
      new URL("/settings/integrations?error=invalid_state", req.url)
    );
  }

  // Clean up used state
  await supabase
    .from("integration_states")
    .delete()
    .eq("user_id", user.id)
    .eq("provider", "quickbooks");

  // Exchange code for tokens
  const clientId = process.env.QBO_CLIENT_ID!;
  const clientSecret = process.env.QBO_CLIENT_SECRET!;
  const redirectUri = process.env.QBO_REDIRECT_URI!;

  try {
    const tokens = await exchangeQuickBooksCode(
      { clientId, clientSecret, redirectUri },
      code,
      realmId
    );

    // Store tokens securely in Supabase
    await supabase.from("integration_tokens").upsert({
      user_id: user.id,
      provider: "quickbooks",
      access_token: tokens.accessToken,
      refresh_token: tokens.refreshToken,
      realm_id: tokens.realmId,
      expires_at: new Date(tokens.expiresAt).toISOString(),
      updated_at: new Date().toISOString(),
    });

    console.log(`[QuickBooks] OAuth complete for user ${user.id}, realmId ${realmId}`);

    return NextResponse.redirect(
      new URL("/settings/integrations?success=quickbooks", req.url)
    );
  } catch (err) {
    console.error("[QuickBooks] Token exchange error:", err);
    return NextResponse.redirect(
      new URL("/settings/integrations?error=token_exchange_failed", req.url)
    );
  }
}
