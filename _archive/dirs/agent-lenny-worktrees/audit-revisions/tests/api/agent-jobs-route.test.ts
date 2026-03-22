import { beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";

const mockGetUser = vi.fn();
const mockEnqueue = vi.fn();
const mockGetJob = vi.fn();

vi.mock("@/utils/supabase/server", () => ({
  createClient: vi.fn(async () => ({
    auth: {
      getUser: mockGetUser,
    },
  })),
}));

vi.mock("@/lib/agent/worker", () => ({
  JobQueue: {
    enqueue: (...args: unknown[]) => mockEnqueue(...args),
    getJob: (...args: unknown[]) => mockGetJob(...args),
  },
}));

describe("/api/agent/jobs auth + tenant isolation", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockGetUser.mockResolvedValue({ data: { user: { id: "user-a" } } });
    mockEnqueue.mockResolvedValue("job-123");
  });

  it("POST returns 401 when unauthenticated", async () => {
    mockGetUser.mockResolvedValueOnce({ data: { user: null } });
    const { POST } = await import("../../src/app/api/agent/jobs/route");

    const req = new NextRequest("http://localhost:3000/api/agent/jobs", {
      method: "POST",
      body: JSON.stringify({ type: "full_validation" }),
      headers: { "Content-Type": "application/json" },
    });

    const res = await POST(req);
    expect(res.status).toBe(401);
    expect(mockEnqueue).not.toHaveBeenCalled();
  });

  it("GET returns 401 when unauthenticated", async () => {
    mockGetUser.mockResolvedValueOnce({ data: { user: null } });
    const { GET } = await import("../../src/app/api/agent/jobs/route");

    const req = new NextRequest("http://localhost:3000/api/agent/jobs?id=job-123");
    const res = await GET(req);

    expect(res.status).toBe(401);
    expect(mockGetJob).not.toHaveBeenCalled();
  });

  it("GET masks cross-tenant access as not found", async () => {
    mockGetJob.mockResolvedValueOnce({ id: "job-123", userId: "user-b", status: "pending" });
    const { GET } = await import("../../src/app/api/agent/jobs/route");

    const req = new NextRequest("http://localhost:3000/api/agent/jobs?id=job-123");
    const res = await GET(req);

    expect(res.status).toBe(404);
  });

  it("GET returns job for same-tenant owner", async () => {
    mockGetJob.mockResolvedValueOnce({ id: "job-123", userId: "user-a", status: "pending" });
    const { GET } = await import("../../src/app/api/agent/jobs/route");

    const req = new NextRequest("http://localhost:3000/api/agent/jobs?id=job-123");
    const res = await GET(req);

    expect(res.status).toBe(200);
    const payload = await res.json();
    expect(payload.id).toBe("job-123");
  });
});
