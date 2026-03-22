import { describe, it, expect, vi, beforeEach } from "vitest";
import { requireEstimateAccess } from "@/lib/auth-utils";
import { adminDb } from "@/lib/db";

// Mock dependencies
vi.mock("@/utils/supabase/server", () => ({
  createClient: vi.fn(),
}));

vi.mock("@/lib/db", () => ({
  adminDb: {
    from: vi.fn(),
  },
}));

import { createClient } from "@/utils/supabase/server";

describe("requireEstimateAccess (Security)", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("should deny access if not authenticated", async () => {
    // Mock user not logged in
    vi.mocked(createClient).mockResolvedValue({
      auth: { getUser: vi.fn().mockResolvedValue({ data: { user: null }, error: new Error("Not logged in") }) },
    } as any);

    const result = await requireEstimateAccess("test-estimate-id");
    expect(result.authorized).toBe(false);
    expect(result.status).toBe(401);
  });

  it("should allow access with a valid share token even if not authenticated", async () => {
    const mockData = { id: "test-estimate-id", share_token: "valid-token" };
    
    // Mock DB response for share token
    const selectMock = vi.fn().mockReturnThis();
    const eqMock1 = vi.fn().mockReturnThis();
    const eqMock2 = vi.fn().mockReturnThis();
    const singleMock = vi.fn().mockResolvedValue({ data: mockData, error: null });
    
    vi.mocked(adminDb.from).mockReturnValue({
      select: selectMock,
      eq: eqMock1.mockImplementation((field, value) => {
        if (field === "id") return { eq: eqMock2 };
        return { single: singleMock };
      }),
    } as any);

    // Override the chained calls to eventually return singleMock
    eqMock2.mockReturnValue({ single: singleMock });

    const result = await requireEstimateAccess("test-estimate-id", "valid-token");
    
    expect(result.authorized).toBe(true);
    expect(result.data).toEqual(mockData);
  });

  it("should deny access for cross-tenant IDs (user requests someone else's estimate)", async () => {
    // Mock user A logged in
    vi.mocked(createClient).mockResolvedValue({
      auth: { getUser: vi.fn().mockResolvedValue({ data: { user: { id: "user-A" } }, error: null }) },
    } as any);

    // Mock DB returning no record because user_id does not match
    const selectMock = vi.fn().mockReturnThis();
    const eqMock1 = vi.fn().mockReturnThis();
    const eqMock2 = vi.fn().mockReturnThis();
    const singleMock = vi.fn().mockResolvedValue({ data: null, error: new Error("Not found") });

    vi.mocked(adminDb.from).mockReturnValue({
      select: selectMock,
      eq: eqMock1.mockImplementation(() => ({ eq: eqMock2 })),
    } as any);
    
    eqMock2.mockReturnValue({ single: singleMock });

    const result = await requireEstimateAccess("someone-elses-estimate-id");
    
    expect(result.authorized).toBe(false);
    expect(result.status).toBe(404); // Or 403, based on implementation
  });

  it("should allow access when user owns the estimate", async () => {
    const mockData = { id: "my-estimate-id", user_id: "user-A" };
    
    // Mock user A logged in
    vi.mocked(createClient).mockResolvedValue({
      auth: { getUser: vi.fn().mockResolvedValue({ data: { user: { id: "user-A" } }, error: null }) },
    } as any);

    // Mock DB returning the record
    const selectMock = vi.fn().mockReturnThis();
    const eqMock1 = vi.fn().mockReturnThis();
    const eqMock2 = vi.fn().mockReturnThis();
    const singleMock = vi.fn().mockResolvedValue({ data: mockData, error: null });

    vi.mocked(adminDb.from).mockReturnValue({
      select: selectMock,
      eq: eqMock1.mockImplementation(() => ({ eq: eqMock2 })),
    } as any);
    
    eqMock2.mockReturnValue({ single: singleMock });

    const result = await requireEstimateAccess("my-estimate-id");
    
    expect(result.authorized).toBe(true);
    expect(result.data).toEqual(mockData);
  });
});
