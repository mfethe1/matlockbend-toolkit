import { afterEach, describe, expect, it, vi } from "vitest";
import { getSafeCallbackOrigin } from "../src/lib/auth-callback";

function mockRequest(origin: string, headers?: Record<string, string>) {
  return {
    headers: {
      get: (key: string) => headers?.[key.toLowerCase()] ?? null,
    },
    nextUrl: {
      origin,
    },
  } as any;
}

describe("auth callback origin safety", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it("never returns loopback in production", () => {
    vi.stubEnv("NODE_ENV", "production");
    vi.stubEnv("NEXT_PUBLIC_SITE_URL", "https://buildbid.app");

    expect(getSafeCallbackOrigin(mockRequest("https://0.0.0.0:3000"))).toBe("https://buildbid.app");
    expect(getSafeCallbackOrigin(mockRequest("http://localhost:3000"))).toBe("https://buildbid.app");
  });

  it("uses forwarded origin when safe", () => {
    vi.stubEnv("NODE_ENV", "production");
    const req = mockRequest("http://0.0.0.0:3000", {
      "x-forwarded-proto": "https",
      "x-forwarded-host": "buildbid.app",
    });
    expect(getSafeCallbackOrigin(req)).toBe("https://buildbid.app");
  });
});
