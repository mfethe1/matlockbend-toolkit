import { beforeEach, describe, expect, it, vi } from "vitest";

type EstimateRow = { id: string; project_name: string; data?: Record<string, unknown> };

const dbState: {
  rows: EstimateRow[];
  inserted: Record<string, unknown>[];
  deletedIds: string[];
} = {
  rows: [],
  inserted: [],
  deletedIds: [],
};

vi.mock("@/lib/db", () => {
  const selectBuilder = {
    eq: vi.fn(() => selectBuilder),
    order: vi.fn(() => selectBuilder),
    limit: vi.fn(async () => ({ data: dbState.rows, error: null })),
  };

  const deleteBuilder = {
    in: vi.fn(async (_column: string, ids: string[]) => {
      dbState.deletedIds.push(...ids);
      return { error: null };
    }),
  };

  return {
    adminDb: {
      from: vi.fn((table: string) => {
        if (table !== "estimates") throw new Error("unexpected table");
        return {
          select: vi.fn(() => selectBuilder),
          insert: vi.fn(async (payload: Record<string, unknown>) => {
            dbState.inserted.push(payload);
            return { error: null };
          }),
          delete: vi.fn(() => deleteBuilder),
        };
      }),
    },
  };
});

describe("ensureUserOnboardingSample", () => {
  beforeEach(() => {
    dbState.rows = [];
    dbState.inserted = [];
    dbState.deletedIds = [];
    vi.resetModules();
  });

  it("creates exactly one onboarding sample for a brand-new user", async () => {
    const { ensureUserOnboardingSample, ONBOARDING_SAMPLE_PROJECT_NAME } = await import("../src/lib/onboarding");

    await ensureUserOnboardingSample("user-1");

    expect(dbState.inserted).toHaveLength(1);
    expect(dbState.inserted[0].project_name).toBe(ONBOARDING_SAMPLE_PROJECT_NAME);
    expect((dbState.inserted[0].data as Record<string, unknown>).meta).toMatchObject({
      isOnboardingSample: true,
    });
  });

  it("does not create duplicates for existing users", async () => {
    dbState.rows = [
      {
        id: "a",
        project_name: "Getting Started Example",
        data: { meta: { isOnboardingSample: true } },
      },
    ];

    const { ensureUserOnboardingSample } = await import("../src/lib/onboarding");

    await ensureUserOnboardingSample("user-1");

    expect(dbState.inserted).toHaveLength(0);
  });

  it("deduplicates extra onboarding samples down to one", async () => {
    dbState.rows = [
      { id: "sample-1", project_name: "Getting Started Example", data: { meta: { isOnboardingSample: true } } },
      { id: "sample-2", project_name: "Getting Started Example", data: { meta: { isOnboardingSample: true } } },
    ];

    const { ensureUserOnboardingSample } = await import("../src/lib/onboarding");

    await ensureUserOnboardingSample("user-1");

    expect(dbState.deletedIds).toEqual(["sample-2"]);
    expect(dbState.inserted).toHaveLength(0);
  });
});
