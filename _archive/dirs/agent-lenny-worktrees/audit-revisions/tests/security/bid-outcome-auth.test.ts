import { beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";

const mocks = vi.hoisted(() => {
  const getUser = vi.fn();
  const createServerClient = vi.fn(async () => ({ auth: { getUser } }));

  const adminDbFrom = vi.fn();
  const adminDb = { from: adminDbFrom };

  const bidOutcomesUpsert = vi.fn();
  const bidOutcomesSelectBuilder = {
    eq: vi.fn().mockReturnThis(),
    order: vi.fn().mockReturnThis(),
    limit: vi.fn().mockResolvedValue({ data: [] }),
  };

  const supabaseFrom = vi.fn((table: string) => {
    if (table === "bid_outcomes") {
      return {
        upsert: bidOutcomesUpsert,
        select: vi.fn(() => bidOutcomesSelectBuilder),
      };
    }
    return { upsert: vi.fn(), select: vi.fn(() => bidOutcomesSelectBuilder) };
  });

  const createSupabaseClient = vi.fn(() => ({ from: supabaseFrom }));

  return {
    getUser,
    createServerClient,
    adminDbFrom,
    adminDb,
    bidOutcomesUpsert,
    bidOutcomesSelectBuilder,
    supabaseFrom,
    createSupabaseClient,
  };
});

vi.mock("@/utils/supabase/server", () => ({
  createClient: mocks.createServerClient,
}));

vi.mock("@/lib/db", () => ({
  adminDb: mocks.adminDb,
}));

vi.mock("@supabase/supabase-js", () => ({
  createClient: mocks.createSupabaseClient,
}));

import { GET, POST } from "@/app/api/bid-outcome/route";

function mockOwnedEstimateQuery(result: { data: any; error: any }) {
  const single = vi.fn().mockResolvedValue(result);
  const eqUser = vi.fn().mockReturnValue({ single });
  const eqId = vi.fn().mockReturnValue({ eq: eqUser });

  mocks.adminDbFrom.mockReturnValue({
    select: vi.fn().mockReturnValue({ eq: eqId }),
  });
}

describe("/api/bid-outcome auth + tenancy", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    process.env.NEXT_PUBLIC_SUPABASE_URL = "https://example.supabase.co";
    process.env.SUPABASE_SERVICE_ROLE_KEY = "service-key";
  });

  it("POST denies anonymous access", async () => {
    mocks.getUser.mockResolvedValue({ data: { user: null }, error: new Error("Unauthorized") });

    const request = new NextRequest("http://localhost/api/bid-outcome", {
      method: "POST",
      body: JSON.stringify({ estimateId: "est-1", outcome: "won" }),
      headers: { "content-type": "application/json" },
    });

    const response = await POST(request);
    expect(response.status).toBe(401);
    expect(await response.json()).toEqual({ error: "Unauthorized" });
  });

  it("POST rejects cross-tenant estimateId tampering", async () => {
    mocks.getUser.mockResolvedValue({ data: { user: { id: "user-a" } }, error: null });
    mockOwnedEstimateQuery({ data: null, error: new Error("Not found") });

    const request = new NextRequest("http://localhost/api/bid-outcome", {
      method: "POST",
      body: JSON.stringify({ estimateId: "est-owned-by-user-b", outcome: "lost" }),
      headers: { "content-type": "application/json" },
    });

    const response = await POST(request);
    expect(response.status).toBe(404);
    expect(await response.json()).toEqual({ error: "Estimate not found" });
    expect(mocks.bidOutcomesUpsert).not.toHaveBeenCalled();
  });

  it("GET denies anonymous access", async () => {
    mocks.getUser.mockResolvedValue({ data: { user: null }, error: new Error("Unauthorized") });

    const request = new NextRequest("http://localhost/api/bid-outcome", {
      method: "GET",
    });

    const response = await GET(request);
    expect(response.status).toBe(401);
    expect(await response.json()).toEqual({ error: "Unauthorized" });
  });

  it("GET enforces tenant-scoped read for non-admin callers", async () => {
    mocks.getUser.mockResolvedValue({ data: { user: { id: "user-a" } }, error: null });

    const request = new NextRequest("http://localhost/api/bid-outcome", {
      method: "GET",
    });

    const response = await GET(request);

    expect(response.status).toBe(200);
    expect(mocks.bidOutcomesSelectBuilder.eq).toHaveBeenCalledWith("estimates.user_id", "user-a");
  });

  it("GET blocks aggregate scope for non-admin callers", async () => {
    mocks.getUser.mockResolvedValue({ data: { user: { id: "user-a", app_metadata: { role: "user" } } }, error: null });

    const request = new NextRequest("http://localhost/api/bid-outcome?scope=all", {
      method: "GET",
    });

    const response = await GET(request);

    expect(response.status).toBe(403);
    expect(await response.json()).toEqual({ error: "Forbidden" });
  });
});
