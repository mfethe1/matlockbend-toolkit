/**
 * GET /api/integrations/quickbooks/auth
 *
 * Initiates the QuickBooks OAuth 2.0 flow.
 * Redirects the user to Intuit's authorization page.
 */

import { NextRequest, NextResponse } from "next/server";
import { createClient } from "@/utils/supabase/server";
import { getQuickBooksAuthUrl } from "@/lib/connectors/quickbooks";
import { randomBytes } from "crypto";

export async function GET(req: NextRequest) {
  const supabase = await createClient();
  const { data: { user } } = await supabase.auth.getUser();
  if (!user) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  const clientId = process.env.QBO_CLIENT_ID;
  const redirectUri = process.env.QBO_REDIRECT_URI;

  if (!clientId || !redirectUri) {
    return NextResponse.json(
      { error: "QuickBooks integration not configured. Missing QBO_CLIENT_ID or QBO_REDIRECT_URI." },
      { status: 500 }
    );
  }

  // Generate CSRF state token and store in Supabase for validation
  const state = randomBytes(32).toString("hex");

  // Store state in user metadata for validation in callback
  await supabase.from("integration_states").upsert({
    user_id: user.id,
    provider: "quickbooks",
    state,
    created_at: new Date().toISOString(),
  });

  const authUrl = getQuickBooksAuthUrl(
    {
      clientId,
      clientSecret: "", // not needed for auth URL
      redirectUri,
    },
    state
  );

  return NextResponse.redirect(authUrl);
}
