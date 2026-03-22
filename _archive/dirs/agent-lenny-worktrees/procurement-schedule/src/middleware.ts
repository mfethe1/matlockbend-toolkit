import { NextResponse, type NextRequest } from "next/server";
import { updateSession } from "@/utils/supabase/middleware";

export async function middleware(request: NextRequest) {
  const isPlaywrightBypass =
    process.env.NODE_ENV !== "production" && request.headers.get("x-playwright-auth") === "1";

  // Use the middleware-specific Supabase client that properly refreshes
  // session tokens and sets cookies on the response.
  const { user: supabaseUser, supabaseResponse } = await updateSession(request);

  const user = isPlaywrightBypass ? { id: "playwright-e2e-user" } : supabaseUser;

  // Handle OAuth callback codes landing on root (Supabase redirect_to fallback)
  // When Supabase's redirect URL allowlist doesn't include /auth/callback,
  // it sends the code to the Site URL root instead. Forward it to our callback handler.
  const code = request.nextUrl.searchParams.get("code");
  if (code && request.nextUrl.pathname === "/") {
    const callbackUrl = request.nextUrl.clone();
    callbackUrl.pathname = "/auth/callback";
    return NextResponse.redirect(callbackUrl);
  }

  // API routes handle their own auth — never redirect them to /login (they
  // return JSON 401s already).  Redirecting a POST /api/upload to /login
  // causes the browser fetch to follow the redirect and get back HTML, which
  // blows up JSON.parse on the client with "Unexpected token '<'".
  const isApiRoute = request.nextUrl.pathname.startsWith("/api/");
  if (isApiRoute) {
    return NextResponse.next();
  }

  // Protected routes logic (page routes only, not /api/*)
  const protectedPaths = ["/upload", "/dashboard", "/estimate", "/quote", "/verify", "/billing", "/demo"];
  const isProtected = protectedPaths.some((p) =>
    request.nextUrl.pathname.startsWith(p)
  );

  if (isProtected && !user) {
    const url = request.nextUrl.clone();
    url.pathname = "/login";
    const nextPath = `${request.nextUrl.pathname}${request.nextUrl.search}`;
    url.searchParams.set("next", nextPath);
    return NextResponse.redirect(url);
  }

  // If logged in and hitting /login, redirect to dashboard
  if (request.nextUrl.pathname === "/login" && user) {
    const url = request.nextUrl.clone();
    url.pathname = "/dashboard";
    return NextResponse.redirect(url);
  }

  // Return the supabaseResponse which carries refreshed session cookies
  return supabaseResponse;
}

export const config = {
  matcher: [
    "/((?!_next/static|_next/image|favicon.ico|.*\\.(?:svg|png|jpg|jpeg|gif|webp)$).*)",
  ],
};
