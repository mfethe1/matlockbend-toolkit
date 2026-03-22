import { expect } from "@playwright/test";
import { test } from "./fixtures/auth";
import path from "path";
import fs from "fs";

const PDF_PATH = "/Users/mfethe/Downloads/Ecker Mock Construction Process Real Scenario.pdf";

test.describe("Real PDF Upload Test", () => {
  test("Uploads the Ecker PDF and generates estimate", async ({ authenticatedPage }) => {
    // 1. Check if the file exists locally
    expect(fs.existsSync(PDF_PATH)).toBe(true);

    // 2. Go to upload page
    await authenticatedPage.goto("/upload");

    // 3. Set the file in the file input
    await authenticatedPage.setInputFiles('input[type="file"]', PDF_PATH);

    // 4. Check if the file is shown in the list
    await expect(authenticatedPage.locator('text=Ecker Mock Construction Process')).toBeVisible({ timeout: 10000 });

    // 5. Click the "Extract & Estimate" button (the button text is "Analyze & Generate Estimate")
    const uploadButton = authenticatedPage.locator('button:has-text("Generate Professional Estimate")');
    await expect(uploadButton).toBeVisible();
    await uploadButton.click();

    // 6. Wait for the loading states to finish
    // The UI redirects to /estimate/[id] upon success. We wait for the URL change.
    await authenticatedPage.waitForURL(/\/estimate\/.+/, { timeout: 180000 }); // 3 mins max for extraction
    
    // 7. Verify we are on the estimate page and it shows success
    await expect(authenticatedPage.locator('text=Ecker Mock Construction')).toBeVisible({ timeout: 15000 });
  });
});
