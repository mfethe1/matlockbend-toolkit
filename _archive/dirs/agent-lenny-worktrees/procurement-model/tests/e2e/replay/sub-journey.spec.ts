import { mkdirSync } from "node:fs";
import path from "node:path";
import { test, expect } from "../fixtures/auth";

const estimateId = "replay-sub-estimate-001";

const mockEstimate = {
  estimate: {
    id: estimateId,
    projectName: "Replay Sub Journey Project",
    createdAt: new Date().toISOString(),
    status: "review",
    lineItems: [
      {
        id: "li-1",
        description: "Concrete Sidewalk",
        quantity: 4300,
        unit: "SF",
        unitCost: 8.5,
        totalCost: 36550,
        category: "Concrete",
        confidence: 0.93,
      },
    ],
    rooms: [{ name: "test", area_sf: 100 }],
    subtotal: 36550,
    markup: 20,
    total: 43860,
    lowRange: 33000,
    highRange: 47000,
  },
};

const screenshotDir = path.join(process.cwd(), "test-results", "replay");

async function checkpoint(page: import("@playwright/test").Page, name: string) {
  mkdirSync(screenshotDir, { recursive: true });
  await page.screenshot({ path: path.join(screenshotDir, `sub-${name}.png`), fullPage: true });
}

test.describe("Replay · Subcontractor journey", () => {
  test("forced ?view=contractor on subcontractor token stays subcontractor", async ({ authenticatedPage: page }) => {
    await page.route(`**/api/estimate/${estimateId}*`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          ...mockEstimate,
          allowedView: "subcontractor",
          effectiveView: "subcontractor",
        }),
      });
    });

    await page.goto(`/share/${estimateId}?view=contractor`);
    await expect(page.getByText(/scope only/i)).toBeVisible();
    await expect(page.getByText(/revenue breakdown/i)).toHaveCount(0);
    await expect(page.getByRole("button", { name: /edit markup & pricing/i })).toHaveCount(0);
  });

  test("subcontractor share view hides GC pricing and shows quote placeholders", async ({ authenticatedPage: page }) => {
    await page.route(`**/api/estimate/${estimateId}*`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          ...mockEstimate,
          allowedView: "subcontractor",
          effectiveView: "subcontractor",
        }),
      });
    });

    await page.goto(`/share/${estimateId}?view=subcontractor`);
    await expect(page.getByRole("heading", { name: /replay sub journey project/i })).toBeVisible();
    await checkpoint(page, "sub-view-loaded");

    await expect(page.getByText(/scope only/i)).toBeVisible();
    await expect(page.getByText(/add your pricing below/i)).toBeVisible();

    await expect(page.getByText(/revenue breakdown/i)).toHaveCount(0);
    await expect(page.getByRole("button", { name: /edit markup & pricing/i })).toHaveCount(0);
    await expect(page.getByText(/base cost/i)).toHaveCount(0);

    await expect(page.getByRole("columnheader", { name: /your unit price/i })).toBeVisible();
    await expect(page.getByRole("columnheader", { name: /your total/i })).toBeVisible();

    await expect(page.locator("text=__________").first()).toBeVisible();
    await checkpoint(page, "placeholders-visible");
  });
});
