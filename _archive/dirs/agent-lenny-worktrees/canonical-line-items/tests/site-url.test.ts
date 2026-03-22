import { afterEach, describe, expect, it, vi } from "vitest";
import { getConfiguredSiteOrigin, sanitizeOrigin } from "../src/lib/site-url";

describe("site url safety", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it("rejects loopback origins in production", () => {
    vi.stubEnv("NODE_ENV", "production");
    expect(sanitizeOrigin("https://0.0.0.0:3000", { allowLoopback: false })).toBeNull();
    expect(sanitizeOrigin("http://localhost:3000", { allowLoopback: false })).toBeNull();
  });

  it("allows loopback origins for local development", () => {
    expect(sanitizeOrigin("http://localhost:3000", { allowLoopback: true })).toBe("http://localhost:3000");
  });

  it("falls back to buildbid.app if configured SITE_URL is loopback in production", () => {
    vi.stubEnv("NODE_ENV", "production");
    vi.stubEnv("NEXT_PUBLIC_SITE_URL", "https://0.0.0.0:3000");
    vi.stubEnv("NEXT_PUBLIC_APP_URL", "");
    vi.stubEnv("SITE_URL", "");
    expect(getConfiguredSiteOrigin()).toBe("https://buildbid.app");
  });
});
