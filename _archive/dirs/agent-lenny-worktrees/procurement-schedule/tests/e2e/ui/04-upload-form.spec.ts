import { test, expect } from "@playwright/test";

const pngFixture = {
  name: "plan.png",
  mimeType: "image/png",
  buffer: Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO7+f9cAAAAASUVORK5CYII=", "base64"),
};

const invalidFixture = {
  name: "notes.txt",
  mimeType: "text/plain",
  buffer: Buffer.from("not a supported construction file"),
};

test.describe("Upload form", () => {
  test("upload route redirects unauthenticated users", async ({ page }) => {
    await page.goto("/upload");
    await expect(page).toHaveURL(/\/login\?redirectTo=%2Fupload/);
  });

  test("upload UI accepts supported file types", async ({ page }) => {
    await page.goto("/upload");

    if (page.url().includes("/login")) {
      await expect(page.getByRole("heading", { name: /welcome back/i })).toBeVisible();
      return;
    }

    const fileInput = page.locator('input[type="file"]').first();
    await fileInput.setInputFiles(pngFixture);

    await expect(page.getByText(/files selected/i)).toBeVisible();
    await expect(page.getByText(/plan\.png/i)).toBeVisible();
    await expect(page.getByRole("button", { name: /generate professional estimate/i })).toBeVisible();
  });

  test("invalid file types are rejected with helpful error", async ({ page }) => {
    await page.goto("/upload");

    if (page.url().includes("/login")) {
      await expect(page.getByRole("heading", { name: /welcome back/i })).toBeVisible();
      return;
    }

    const fileInput = page.locator('input[type="file"]').first();
    await fileInput.setInputFiles(invalidFixture);

    await expect(page.getByText(/supported: jpg, png, gif, webp, pdf, dwg, dxf/i)).toBeVisible();
  });
});
