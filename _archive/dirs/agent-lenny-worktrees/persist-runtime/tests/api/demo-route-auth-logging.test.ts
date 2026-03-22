import { beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";

const mockGetUser = vi.fn();
const mockGenerateEstimate = vi.fn();
const mockPersistEstimate = vi.fn();
const mockCacheEstimateInMemory = vi.fn();
const mockGetUsageActorSnapshot = vi.fn();
const mockLogUsageEvent = vi.fn();

vi.mock("@/utils/supabase/server", () => ({
  createClient: vi.fn(async () => ({
    auth: { getUser: mockGetUser },
  })),
}));

vi.mock("@/lib/estimate-engine", () => ({
  generateEstimate: (...args: unknown[]) => mockGenerateEstimate(...args),
}));

vi.mock("@/lib/estimate-storage", () => ({
  persistEstimate: (...args: unknown[]) => mockPersistEstimate(...args),
  cacheEstimateInMemory: (...args: unknown[]) => mockCacheEstimateInMemory(...args),
}));

vi.mock("@/lib/usage-audit", () => ({
  getUsageActorSnapshot: (...args: unknown[]) => mockGetUsageActorSnapshot(...args),
  logUsageEvent: (...args: unknown[]) => mockLogUsageEvent(...args),
}));

describe("POST /api/demo auth + usage logging", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockGetUser.mockResolvedValue({ data: { user: { id: "user-1", email: "demo@buildbid.app" } }, error: null });
    mockGetUsageActorSnapshot.mockResolvedValue({
      userId: "user-1",
      userEmail: "demo@buildbid.app",
      subscriptionTier: "starter",
      subscriptionStatus: "active",
      paymentStatus: "paid",
      credits: 7,
    });
    mockGenerateEstimate.mockReturnValue({
      id: "est-demo-1",
      projectName: "Demo Estimate",
      lineItems: [{ description: "item" }],
      total: 123456,
    });
    mockPersistEstimate.mockResolvedValue(true);
  });

  it("returns 401 and logs blocked usage when unauthenticated", async () => {
    mockGetUser.mockResolvedValueOnce({ data: { user: null }, error: null });
    const { POST } = await import("../../src/app/api/demo/route");

    const req = new NextRequest("http://localhost/api/demo", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ scenario: "civil-site-demo" }),
    });

    const res = await POST(req);
    const body = await res.json();

    expect(res.status).toBe(401);
    expect(body.error).toMatch(/sign in/i);
    expect(mockLogUsageEvent).toHaveBeenCalledWith(
      expect.objectContaining({
        route: "/api/demo",
        eventName: "demo_estimate_blocked_unauthenticated",
        statusCode: 401,
        blocked: true,
        rawInput: { scenario: "civil-site-demo" },
      }),
    );
  });

  it("persists authenticated demo estimates and logs monetization context", async () => {
    const { POST } = await import("../../src/app/api/demo/route");

    const req = new NextRequest("http://localhost/api/demo", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ scenario: "civil-site-demo", prompt: "Show me the premium walkthrough" }),
    });

    const res = await POST(req);
    const body = await res.json();

    expect(res.status).toBe(200);
    expect(body.estimateId).toBe("est-demo-1");
    expect(mockPersistEstimate).toHaveBeenCalledWith(
      expect.objectContaining({ id: "est-demo-1" }),
      "user-1",
      expect.objectContaining({ projectName: expect.any(String) }),
    );
    expect(mockLogUsageEvent).toHaveBeenCalledWith(
      expect.objectContaining({
        route: "/api/demo",
        eventName: "demo_estimate_generated",
        statusCode: 200,
        success: true,
        estimateId: "est-demo-1",
        actor: expect.objectContaining({
          subscriptionTier: "starter",
          subscriptionStatus: "active",
          paymentStatus: "paid",
        }),
        rawInput: {
          scenario: "civil-site-demo",
          prompt: "Show me the premium walkthrough",
        },
        generatedOutput: expect.objectContaining({
          estimateId: "est-demo-1",
          total: 123456,
        }),
      }),
    );
  });
});
