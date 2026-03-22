import { test, expect } from "@playwright/test";

const mockEstimate = {
  estimate: {
    id: "e2e-estimate-002",
    projectName: "Share Export Project",
    createdAt: new Date().toISOString(),
    lineItems: [
      { id: "li-1", description: "Site Prep", quantity: 1, unit: "LS", unitCost: 5000, totalCost: 5000, category: "General", confidence: 0.9 },
    ],
    subtotal: 5000,
    markup: 20,
    total: 6000,
    lowRange: 4500,
    highRange: 7000,
    rooms: [{ name: "test", area_sf: 100 }],
  },
};

test.describe("Share + export workflows", () => {
  test.beforeEach(async ({ page, context }) => {
    await context.grantPermissions(["clipboard-read", "clipboard-write"]);

    await page.route("**/api/estimate/e2e-estimate-002", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(mockEstimate) });
    });

    await page.goto("/share/e2e-estimate-002?view=contractor");
    await expect(page.getByText(/share export project/i)).toBeVisible();
  });

  test("share links generate for customer and contractor views", async ({ page }) => {
    await expect(page.getByText(/customer link:/i)).toBeVisible();
    await expect(page.getByText(/contractor link:/i)).toBeVisible();

    await page.getByRole("button", { name: "Copy" }).first().click();
    await page.getByRole("button", { name: "Copy" }).nth(1).click();
  });

  test("customer/contractor view toggle updates summary cards", async ({ page }) => {
    await page.getByRole("button", { name: /^.*customer$/i }).click();
    await expect(page.getByRole("cell", { name: /total estimate/i })).toBeVisible();

    await page.getByRole("button", { name: /\bcontractor\b/i }).click();
    await expect(page.getByText(/revenue breakdown/i).first()).toBeVisible();
  });

  test("customer view hides contractor-only markup and margin breakdown", async ({ page }) => {
    await page.getByRole("button", { name: /^.*customer$/i }).click();
    await expect(page.getByText(/revenue breakdown/i)).toHaveCount(0);
    await expect(page.getByText(/margin/i)).toHaveCount(0);
  });

  test("contractor view exposes contingency and markup controls", async ({ page }) => {
    await page.getByRole("button", { name: /\bcontractor\b/i }).click();
    await page.getByRole("button", { name: /edit markup & pricing/i }).click();
    await expect(page.getByText(/contingency/i).first()).toBeVisible();
    await expect(page.getByText(/distribute markup evenly/i)).toBeVisible();
  });

  test("csv export actions open export endpoints", async ({ page }) => {
    await page.getByRole("button", { name: /edit markup & pricing/i }).click();

    const [popup1] = await Promise.all([
      page.waitForEvent("popup"),
      page.getByRole("button", { name: /export contractor csv/i }).click(),
    ]);
    await expect(popup1).toHaveURL(/\/api\/estimate\/e2e-estimate-002\/export\?view=contractor&format=csv/);
    await popup1.close();

    const [popup2] = await Promise.all([
      page.waitForEvent("popup"),
      page.getByRole("button", { name: /export customer csv/i }).click(),
    ]);
    await expect(popup2).toHaveURL(/\/api\/estimate\/e2e-estimate-002\/export\?view=customer&format=csv/);
    await popup2.close();
  });

  test("proposal-style export CTA exists on demo estimate page", async ({ page }) => {
    await page.goto("/demo");
    await expect(page.getByRole("button", { name: /export pdf/i })).toBeVisible();
    await expect(page.getByRole("button", { name: /export csv/i })).toBeVisible();
    await expect(page.getByRole("button", { name: /share link/i })).toBeVisible();
  });
});
