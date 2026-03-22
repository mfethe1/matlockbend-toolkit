import { beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";

const mockExchangeCodeForSession = vi.fn();
const mockUpsertProfile = vi.fn();
const mockEnsureUserOnboardingSample = vi.fn();

vi.mock("next/headers", () => ({
  cookies: vi.fn(async () => ({
    getAll: () => [],
    set: vi.fn(),
  })),
}));

vi.mock("@supabase/ssr", () => ({
  createServerClient: vi.fn(() => ({
    auth: {
      exchangeCodeForSession: mockExchangeCodeForSession,
    },
  })),
}));

vi.mock("@/lib/db", () => ({
  upsertProfile: (...args: unknown[]) => mockUpsertProfile(...args),
}));

vi.mock("@/lib/onboarding", () => ({
  ensureUserOnboardingSample: (...args: unknown[]) => mockEnsureUserOnboardingSample(...args),
}));

describe("GET /auth/callback", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    process.env.NEXT_PUBLIC_SUPABASE_URL = "https://example.supabase.co";
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY = "anon-key";
  });

  it("redirects to login with auth_callback when code is missing", async () => {
    const { GET } = await import("../src/app/auth/callback/route");
    const req = new NextRequest("http://localhost:3000/auth/callback");

    const res = await GET(req);

    expect(res.status).toBe(307);
    expect(res.headers.get("location")).toContain("/login?error=auth_callback");
    expect(mockExchangeCodeForSession).not.toHaveBeenCalled();
  });

  it("redirects to login with auth_callback when exchange fails", async () => {
    mockExchangeCodeForSession.mockResolvedValueOnce({
      data: null,
      error: { message: "Invalid grant" },
    });

    const { GET } = await import("../src/app/auth/callback/route");
    const req = new NextRequest("http://localhost:3000/auth/callback?code=bad-code");

    const res = await GET(req);

    expect(res.status).toBe(307);
    const location = res.headers.get("location") || "";
    expect(location).toContain("/login?error=auth_callback");
    const redirectUrl = new URL(location);
    expect(redirectUrl.searchParams.get("message")).toBe("Invalid grant");
  });

  it("exchanges code and redirects to safe relative next path on success", async () => {
    mockExchangeCodeForSession.mockResolvedValueOnce({
      data: {
        session: {
          user: {
            id: "user-123",
            email: "user@example.com",
          },
        },
      },
      error: null,
    });

    const { GET } = await import("../src/app/auth/callback/route");
    const req = new NextRequest("http://localhost:3000/auth/callback?code=good-code&next=%2Fdashboard%2Fprojects");

    const res = await GET(req);

    expect(res.status).toBe(307);
    expect(res.headers.get("location")).toBe("http://localhost:3000/dashboard/projects");
    expect(mockExchangeCodeForSession).toHaveBeenCalledWith("good-code");
    expect(mockUpsertProfile).toHaveBeenCalledWith("user-123", "user@example.com", {});
    expect(mockEnsureUserOnboardingSample).toHaveBeenCalledWith("user-123");
  });

  it("does not allow absolute next URLs and falls back to /dashboard", async () => {
    mockExchangeCodeForSession.mockResolvedValueOnce({
      data: {
        session: {
          user: {
            id: "user-123",
            email: "user@example.com",
          },
        },
      },
      error: null,
    });

    const { GET } = await import("../src/app/auth/callback/route");
    const req = new NextRequest("http://localhost:3000/auth/callback?code=good-code&next=https%3A%2F%2Fevil.com");

    const res = await GET(req);

    expect(res.status).toBe(307);
    expect(res.headers.get("location")).toBe("http://localhost:3000/dashboard");
  });
});
