import { createClient } from "@/utils/supabase/server";
import { NextRequest } from "next/server";

export async function requireUser() {
  const supabase = await createClient();
  const { data, error } = await supabase.auth.getUser();

  if (error || !data.user) {
    throw new Error("UNAUTHORIZED");
  }

  return data.user;
}

export function getIntegrationRedirectUri(request: NextRequest, provider: string) {
  const callbackPath = `/api/integrations/${provider}/callback`;
  return new URL(callbackPath, request.nextUrl.origin).toString();
}

export function encodeOAuthState(payload: Record<string, unknown>) {
  return Buffer.from(JSON.stringify(payload), "utf8").toString("base64url");
}

export function decodeOAuthState<T>(state: string): T {
  return JSON.parse(Buffer.from(state, "base64url").toString("utf8")) as T;
}
