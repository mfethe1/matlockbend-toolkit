import { mkdirSync } from "node:fs";
import path from "node:path";
import { test, expect } from "../fixtures/auth";

const estimateId = "replay-gc-estimate-001";

const uploadedEstimate = {
  estimate: {
    id: estimateId,
    projectName: "Replay GC Journey Project",
    createdAt: new Date().toISOString(),
    status: "review",
    lineItems: [
      {
        id: "li-1",
        description: "Storm Sewer Main",
        quantity: 1200,
        unit: "LF",
        unitCost: 180,
        totalCost: 216000,
        category: "Utilities",
        confidence: 0.91,
      },
      {
        id: "li-2",
        description: "Manholes",
        quantity: 6,
        unit: "EA",
        unitCost: 6900,
        totalCost: 41400,
        category: "Structures",
        confidence: 0.88,
      },
    ],
    rooms: [{ name: "test", area_sf: 100 }],
    subtotal: 257400,
    markup: 20,
    total: 308880,
    lowRange: 240000,
    highRange: 330000,
    confidence: 0.89,
  },
};

const screenshotDir = path.join(process.cwd(), "test-results", "replay");

async function checkpoint(page: import("@playwright/test").Page, name: string) {
  mkdirSync(screenshotDir, { recursive: true });
  await page.screenshot({ path: path.join(screenshotDir, `gc-${name}.png`), fullPage: true });
}

test.describe("Replay · GC journey", () => {
  test("upload -> estimate -> share -> outcomes touchpoint", async ({ authenticatedPage: page }) => {
    await page.route("**/api/upload", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ estimateId }),
      });
    });

    await page.route(`**/api/estimate/${estimateId}`, async (route) => {
      if (route.request().method() === "POST") {
        await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true }) });
        return;
      }

      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify(uploadedEstimate),
      });
    });

    await page.route("**/api/bid-outcome", async (route) => {
      if (route.request().method() === "POST") {
        await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ success: true }) });
        return;
      }

      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ total: 8, won: 4, lost: 2, noBid: 1, pending: 1, winRate: 67, recentOutcomes: [] }),
      });
    });

    await page.goto("/upload");
    await expect(page.getByRole("heading", { name: /upload project documents/i })).toBeVisible();

    const uploadFixture = {
      name: "journey-plan.png",
      mimeType: "image/png",
      buffer: Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO7+f9cAAAAASUVORK5CYII=", "base64"),
    };

    await page.locator('input[type="file"]').setInputFiles(uploadFixture);
    await expect(page.getByText(/files selected/i)).toBeVisible();
    await checkpoint(page, "upload-ready");

    await page.getByRole("button", { name: /generate professional estimate/i }).click();
    await expect(page).toHaveURL(new RegExp(`/estimate/${estimateId}$`));
    await expect(page.getByRole("heading", { name: /replay gc journey project/i })).toBeVisible();
    await checkpoint(page, "estimate-view");

    await page.goto(`/share/${estimateId}?view=contractor`);
    await expect(page.getByText(/share links/i)).toBeVisible();
    await expect(page.getByText(/customer link:/i)).toBeVisible();
    await checkpoint(page, "share-view");

    await page.goto("/dashboard/outcomes");
    await expect(page.getByRole("heading", { name: /bid outcomes/i })).toBeVisible();
    await expect(page.getByText(/win rate/i)).toBeVisible();
    await checkpoint(page, "outcomes-touchpoint");
  });
});
