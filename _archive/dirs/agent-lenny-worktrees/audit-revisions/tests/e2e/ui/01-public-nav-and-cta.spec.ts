import { test, expect } from "@playwright/test";

test.describe("Public nav, footer, and CTA coverage", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/");
  });

  test("navbar brand + sign-in link work", async ({ page }) => {
    await expect(page.getByRole("link", { name: "BuildBid" }).first()).toBeVisible();

    const signIn = page.getByRole("link", { name: /sign in/i });
    await expect(signIn).toBeVisible();
    await signIn.click();
    await expect(page).toHaveURL(/\/login/);
  });

  test("landing page CTA buttons are visible and navigable", async ({ page }) => {
    const startEstimate = page.getByRole("link", { name: /start estimate/i });
    await expect(startEstimate).toBeVisible();
    await expect(startEstimate).toHaveAttribute("href", "/upload");

    const view3DDemo = page.getByRole("button", { name: /view 3d demo/i });
    await expect(view3DDemo).toBeVisible();
  });

  test("footer links render and are clickable", async ({ page }) => {
    const footer = page.locator("footer");
    await expect(footer.getByRole("link", { name: /privacy/i })).toBeVisible();
    await expect(footer.getByRole("link", { name: /terms/i })).toBeVisible();
    await expect(footer.getByRole("link", { name: /support/i })).toBeVisible();

    await footer.getByRole("link", { name: /privacy/i }).click();
    await expect(page).toHaveURL(/#$/);
  });

  test("mobile menu behavior (if present)", async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/");

    const possibleMobileToggle = page.getByRole("button", { name: /menu|navigation|open/i });
    if (await possibleMobileToggle.count()) {
      await possibleMobileToggle.first().click();
      await expect(page.getByRole("link", { name: /sign in/i })).toBeVisible();
    } else {
      // Current navbar has no mobile-hamburger UI; assert baseline nav still present
      await expect(page.getByRole("link", { name: "BuildBid" }).first()).toBeVisible();
      await expect(page.getByRole("link", { name: /sign in/i })).toBeVisible();
    }
  });
});
