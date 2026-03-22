import { test, expect } from "@playwright/test";

const mockEstimate = {
  estimate: {
    id: "e2e-estimate-001",
    projectName: "E2E Test Project",
    createdAt: new Date().toISOString(),
    lineItems: [
      { id: "li-1", description: "Concrete Slab", quantity: 1000, unit: "SF", unitCost: 8, totalCost: 8000, category: "Concrete", confidence: 0.9 },
      { id: "li-2", description: "Rebar", quantity: 500, unit: "LB", unitCost: 1.2, totalCost: 600, category: "Steel", confidence: 0.85 },
    ],
    subtotal: 8600,
    markup: 20,
    total: 10320,
    lowRange: 8000,
    highRange: 12000,
    rooms: [{ name: "test", area_sf: 100 }],
  },
};

test.describe("Estimate actions (share estimate page)", () => {
  test.beforeEach(async ({ page }) => {
    await page.route("**/api/estimate/e2e-estimate-001", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(mockEstimate) });
    });
    await page.route("**/api/estimate/e2e-estimate-001/markup", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true }) });
    });

    await page.goto("/share/e2e-estimate-001?view=contractor");
    await expect(page.getByText(/e2e test project/i)).toBeVisible();
  });

  test("view toggles and 3D tab are functional", async ({ page }) => {
    await page.getByRole("button", { name: /customer/i }).click();
    await expect(page.getByText(/total estimate/i)).toBeVisible();

    await page.getByRole("button", { name: /contractor/i }).click();
    await expect(page.getByText(/internal view/i)).toBeVisible();

    await page.getByRole("button", { name: /3d view/i }).click();
    await expect(page.getByRole("button", { name: /interactive site model/i })).toBeVisible();
  });

  test("markup editor controls can be opened and saved", async ({ page }) => {
    await page.getByRole("button", { name: /edit markup & pricing/i }).click();

    const overheadInput = page.locator('input[type="number"]').first();
    await overheadInput.fill("12");
    await expect(overheadInput).toHaveValue("12");

    await page.getByRole("button", { name: /save markup/i }).click();
    await expect(page.getByText(/saved/i)).toBeVisible();
  });
});
