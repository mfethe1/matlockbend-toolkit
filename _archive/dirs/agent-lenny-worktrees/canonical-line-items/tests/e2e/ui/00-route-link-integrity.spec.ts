import { test, expect } from "@playwright/test";

const ROUTES = [
  "/",
  "/login",
  "/dashboard",
  "/dashboard/projects",
  "/upload",
  "/quote",
  "/billing",
  "/demo",
  "/demo-enterprise",
  "/demo-3d",
  "/image-to-3d",
  "/vision",
  "/memories",
  "/store",
  "/customer",
];

test.describe("UI route integrity", () => {
  for (const route of ROUTES) {
    test(`${route} resolves without 404`, async ({ page }) => {
      const response = await page.goto(route, { waitUntil: "domcontentloaded" });
      expect(response, `No response for ${route}`).not.toBeNull();
      expect(response!.status(), `${route} returned status ${response!.status()}`).toBeLessThan(500);

      await page.waitForLoadState("networkidle").catch(() => {});

      const finalUrl = new URL(page.url());
      expect(finalUrl.pathname.toLowerCase()).not.toContain("404");

      const bodyText = (await page.locator("body").innerText()).toLowerCase();
      expect(bodyText).not.toContain("this page could not be found");
      expect(bodyText).not.toContain("404");
    });
  }
});
