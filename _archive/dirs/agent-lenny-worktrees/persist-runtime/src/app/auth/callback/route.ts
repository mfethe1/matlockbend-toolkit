import { createServerClient } from "@supabase/ssr";
import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";
import { upsertProfile } from "@/lib/db";
import { ensureUserOnboardingSample } from "@/lib/onboarding";

export const dynamic = 'force-dynamic'

function getPublicOrigin(request: NextRequest): string {
  const requestOrigin = request.nextUrl.origin.replace(/\/$/, "");
  const requestHost = request.nextUrl.host.toLowerCase();

  // In local/test contexts, trust request origin to keep deterministic redirects.
  if (
    process.env.NODE_ENV === "test" ||
    requestHost.startsWith("localhost") ||
    requestHost.startsWith("127.0.0.1")
  ) {
    return requestOrigin;
  }

  const configured =
    process.env.NEXT_PUBLIC_SITE_URL ||
    process.env.NEXTAUTH_URL ||
    process.env.SITE_URL;

  if (configured) {
    return configured.replace(/\/$/, "");
  }

  const forwardedProto = request.headers.get("x-forwarded-proto") ?? request.nextUrl.protocol.replace(":", "");
  const forwardedHost = request.headers.get("x-forwarded-host") || request.headers.get("host") || request.nextUrl.host;

  return `${forwardedProto}://${forwardedHost}`.replace(/\/$/, "");
}

function normalizeNextPath(next: string): string {
  // block open redirects; only allow relative app paths
  if (!next.startsWith("/")) return "/dashboard";
  if (next.startsWith("//")) return "/dashboard";
  return next;
}

export async function GET(request: NextRequest) {
  const { nextUrl } = request;
  const code = nextUrl.searchParams.get("code");
  const next = normalizeNextPath(nextUrl.searchParams.get("next") ?? "/dashboard");

  const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL ?? "";
  const supabaseAnonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY ?? "";

  if (!code) {
    const publicOrigin = getPublicOrigin(request);
    const errorUrl = new URL("/login", publicOrigin);
    errorUrl.searchParams.set("error", "auth_callback");
    return NextResponse.redirect(errorUrl);
  }

  if (supabaseUrl && supabaseAnonKey) {
    const cookieStore = await cookies();
    const supabase = createServerClient(supabaseUrl, supabaseAnonKey, {
      cookies: {
        getAll() {
          return cookieStore.getAll();
        },
        setAll(cookiesToSet) {
          try {
            cookiesToSet.forEach(({ name, value, options }) =>
              cookieStore.set(name, value, options)
            );
          } catch {
            // Ignore cookie setting errors in server components
          }
        },
      },
    });

    const { data, error } = await supabase.auth.exchangeCodeForSession(code);
    if (error) {
      console.error("Auth callback error:", error.message);
      const publicOrigin = getPublicOrigin(request);
      const errorUrl = new URL("/login", publicOrigin);
      errorUrl.searchParams.set("error", "auth_callback");
      errorUrl.searchParams.set("message", error.message);
      return NextResponse.redirect(errorUrl);
    }

    // Ensure profile exists with credits persisted so sign-ons don't reset on restart.
    const userId = data?.session?.user?.id;
    const email = data?.session?.user?.email;
    if (userId && email) {
      await upsertProfile(userId, email, {});
      await ensureUserOnboardingSample(userId);
    }
  }

  const publicOrigin = getPublicOrigin(request);
  const redirectUrl = new URL(next, publicOrigin);

  return NextResponse.redirect(redirectUrl);
}
