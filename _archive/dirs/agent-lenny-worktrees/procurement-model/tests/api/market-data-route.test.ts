import { beforeEach, describe, expect, it, vi } from "vitest";

const mockGetUser = vi.fn();
const mockInitMarketDataTables = vi.fn();
const mockScrapeMarketData = vi.fn();

vi.mock("@/utils/supabase/server", () => ({
  createClient: vi.fn(async () => ({
    auth: {
      getUser: mockGetUser,
    },
  })),
}));

vi.mock("@/lib/market-data", () => ({
  initMarketDataTables: (...args: unknown[]) => mockInitMarketDataTables(...args),
  scrapeMarketData: (...args: unknown[]) => mockScrapeMarketData(...args),
  getLocalityMultiplier: vi.fn(() => ({ region: "Indianapolis", overallMultiplier: 1.1 })),
}));

describe("/api/market-data POST auth", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockGetUser.mockResolvedValue({ data: { user: { id: "user-1" } }, error: null });
    mockInitMarketDataTables.mockResolvedValue(undefined);
    mockScrapeMarketData.mockResolvedValue({ updated: 1 });
  });

  it("returns 401 for unauthenticated callers", async () => {
    mockGetUser.mockResolvedValueOnce({ data: { user: null }, error: null });
    const { POST } = await import("../../src/app/api/market-data/route");

    const req = new Request("http://localhost:3000/api/market-data", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({}),
    });

    const res = await POST(req);
    expect(res.status).toBe(401);
    expect(mockInitMarketDataTables).not.toHaveBeenCalled();
  });

  it("allows authenticated callers", async () => {
    const { POST } = await import("../../src/app/api/market-data/route");

    const req = new Request("http://localhost:3000/api/market-data", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({}),
    });

    const res = await POST(req);
    expect(res.status).toBe(200);
    expect(mockInitMarketDataTables).toHaveBeenCalledOnce();
  });
});
