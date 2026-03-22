import { beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";

const mocks = vi.hoisted(() => {
  const getUser = vi.fn();
  const createServerClient = vi.fn(async () => ({ auth: { getUser } }));

  const estimatesSingle = vi.fn();
  const invitesInsertSingle = vi.fn();
  const inviteByTokenSingle = vi.fn();
  const submissionsUpsertSingle = vi.fn();

  const adminFrom = vi.fn((table: string) => {
    if (table === "estimates") {
      return {
        select: vi.fn(() => ({
          eq: vi.fn(() => ({
            eq: vi.fn(() => ({ single: estimatesSingle })),
          })),
        })),
      };
    }

    if (table === "itb_invites") {
      return {
        insert: vi.fn(() => ({ select: vi.fn(() => ({ single: invitesInsertSingle })) })),
        select: vi.fn(() => ({ eq: vi.fn(() => ({ single: inviteByTokenSingle })) })),
        update: vi.fn(() => ({ eq: vi.fn() })),
      };
    }

    if (table === "itb_bid_submissions") {
      return {
        upsert: vi.fn(() => ({ select: vi.fn(() => ({ single: submissionsUpsertSingle })) })),
      };
    }

    return { select: vi.fn(), insert: vi.fn(), upsert: vi.fn(), update: vi.fn() };
  });

  return {
    getUser,
    createServerClient,
    estimatesSingle,
    invitesInsertSingle,
    inviteByTokenSingle,
    submissionsUpsertSingle,
    adminFrom,
  };
});

vi.mock("@/utils/supabase/server", () => ({
  createClient: mocks.createServerClient,
}));

vi.mock("@/lib/db", () => ({
  adminDb: {
    from: mocks.adminFrom,
  },
}));

import { POST as postInvite } from "@/app/api/itb/invites/route";
import { POST as postSubmission } from "@/app/api/itb/submissions/route";

describe("ITB routes", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("creates a trade-scoped invite for owned estimate", async () => {
    mocks.getUser.mockResolvedValue({ data: { user: { id: "gc-1" } }, error: null });
    mocks.estimatesSingle.mockResolvedValue({
      data: {
        id: "est-1",
        project_name: "Project A",
        data: {
          lineItems: [
            {
              id: "li-1",
              category: "Electrical",
              description: "Install conduit and panel",
              quantity: 10,
              unit: "ea",
              unitCost: 100,
              totalCost: 1000,
              confidence: 0.9,
              source: "manual",
            },
          ],
        },
      },
      error: null,
    });

    mocks.invitesInsertSingle.mockResolvedValue({ data: { id: "invite-1", invite_token: "tok-123" }, error: null });

    const request = new NextRequest("http://localhost/api/itb/invites", {
      method: "POST",
      body: JSON.stringify({ estimateId: "est-1", divisionCode: "26", subcontractorEmail: "sub@example.com" }),
      headers: { "content-type": "application/json" },
    });

    const response = await postInvite(request);
    const body = await response.json();

    expect(response.status).toBe(200);
    expect(body.success).toBe(true);
    expect(body.scope.divisionCode).toBe("26");
    expect(body.scope.lineItemCount).toBe(1);
  });

  it("submits bid from invite token and preserves invite trade scope", async () => {
    mocks.inviteByTokenSingle.mockResolvedValue({ data: { id: "invite-1", estimate_id: "est-1", division_code: "26" }, error: null });
    mocks.submissionsUpsertSingle.mockResolvedValue({ data: { id: "sub-1", division_code: "26", quoted_amount: 1200 }, error: null });

    const request = new NextRequest("http://localhost/api/itb/submissions", {
      method: "POST",
      body: JSON.stringify({ inviteToken: "tok-123", quotedAmount: 1200 }),
      headers: { "content-type": "application/json" },
    });

    const response = await postSubmission(request);
    const body = await response.json();

    expect(response.status).toBe(200);
    expect(body.success).toBe(true);
    expect(body.submission.division_code).toBe("26");
  });
});
