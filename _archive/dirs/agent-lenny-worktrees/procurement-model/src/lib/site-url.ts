const BUILD_BID_ORIGIN = "https://buildbid.app"; // safety fallback only

export function isLoopbackHostname(hostname: string): boolean {
  return hostname === "localhost" || hostname === "127.0.0.1" || hostname === "0.0.0.0";
}

export function sanitizeOrigin(
  value?: string | null,
  options?: { allowLoopback?: boolean },
): string | null {
  if (!value) return null;
  try {
    const url = new URL(value);
    if (!options?.allowLoopback && isLoopbackHostname(url.hostname)) {
      return null;
    }
    return url.origin;
  } catch {
    return null;
  }
}

export function getConfiguredSiteOrigin(): string {
  const allowLoopback = process.env.NODE_ENV !== "production";
  const resolved =
    sanitizeOrigin(process.env.NEXT_PUBLIC_APP_URL, { allowLoopback }) ||
    sanitizeOrigin(process.env.NEXT_PUBLIC_SITE_URL, { allowLoopback }) ||
    sanitizeOrigin(process.env.SITE_URL, { allowLoopback });

  if (resolved) return resolved;

  if (process.env.NODE_ENV === "production") {
    console.warn("[auth] No valid APP/SITE origin configured. Falling back to https://buildbid.app");
  }
  return BUILD_BID_ORIGIN;
}

export function getBrowserSafeSiteOrigin(): string {
  const configured = getConfiguredSiteOrigin();
  if (typeof window === "undefined") {
    return configured;
  }

  const browserOrigin = sanitizeOrigin(window.location.origin, {
    allowLoopback: process.env.NODE_ENV !== "production",
  });
  return browserOrigin || configured;
}

export const AUTH_CALLBACK_PATH = "/auth/callback";
