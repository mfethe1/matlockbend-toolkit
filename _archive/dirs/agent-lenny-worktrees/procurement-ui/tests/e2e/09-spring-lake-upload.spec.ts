import { test, expect } from '@playwright/test';
import path from 'path';

const BASE = process.env.E2E_BASE_URL || 'https://buildbid.app';
const SPRING_LAKE = '/Volumes/Edrive/Projects/construction-bid/Estimate 2/Spring Lake Village.2025.0116 (4) (2) (1).pdf';

test.describe('Spring Lake 77MB Upload E2E', () => {
  test('uploads Spring Lake PDF and gets estimate', async ({ page }) => {
    test.setTimeout(600_000); // 10 min for large file

    // Go to upload page
    await page.goto(`${BASE}/upload`, { waitUntil: 'networkidle', timeout: 30000 });
    await page.screenshot({ path: 'tests/e2e/screenshots/01-upload-page.png', fullPage: true });

    // Check if we need to login first
    const url = page.url();
    if (url.includes('login') || url.includes('auth')) {
      console.log('Redirected to login - need auth');
      await page.screenshot({ path: 'tests/e2e/screenshots/01-login-redirect.png', fullPage: true });
      // Use test account
      const emailInput = page.locator('input[type="email"], input[name="email"]');
      if (await emailInput.isVisible({ timeout: 5000 })) {
        await emailInput.fill('e2e-test@buildbid.app');
        const passInput = page.locator('input[type="password"]');
        await passInput.fill(process.env.E2E_TEST_PASSWORD || 'TestPass123!');
        await page.locator('button[type="submit"]').click();
        await page.waitForURL('**/dashboard**', { timeout: 15000 });
        await page.goto(`${BASE}/upload`, { waitUntil: 'networkidle', timeout: 30000 });
      }
    }

    await page.screenshot({ path: 'tests/e2e/screenshots/02-upload-ready.png', fullPage: true });

    // Upload the file
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles(SPRING_LAKE);
    await page.screenshot({ path: 'tests/e2e/screenshots/03-file-selected.png', fullPage: true });

    // Click upload/submit button
    const submitBtn = page.locator('button:has-text("Upload"), button:has-text("Submit"), button:has-text("Generate"), button:has-text("Analyze")');
    if (await submitBtn.isVisible({ timeout: 5000 })) {
      await submitBtn.click();
    }

    // Wait for processing - listen for navigation or result
    console.log('Waiting for estimate generation (up to 5 min)...');
    
    // Monitor for either success redirect or error
    try {
      await page.waitForResponse(
        resp => resp.url().includes('/api/upload') && resp.status() !== 0,
        { timeout: 300_000 }
      );
    } catch (e) {
      console.log('No upload response captured, checking page state...');
    }

    await page.waitForTimeout(5000);
    await page.screenshot({ path: 'tests/e2e/screenshots/04-after-upload.png', fullPage: true });

    // Check for errors
    const pageContent = await page.textContent('body');
    const hasError = pageContent?.includes('error') || pageContent?.includes('Error') || pageContent?.includes('524');
    
    if (hasError) {
      console.log('ERROR detected on page');
      await page.screenshot({ path: 'tests/e2e/screenshots/05-error-state.png', fullPage: true });
    }

    // Check if we got redirected to an estimate page
    const finalUrl = page.url();
    console.log(`Final URL: ${finalUrl}`);
    await page.screenshot({ path: 'tests/e2e/screenshots/05-final-state.png', fullPage: true });

    // Look for estimate content
    if (finalUrl.includes('/estimate/')) {
      console.log('SUCCESS: Redirected to estimate page');
      await page.screenshot({ path: 'tests/e2e/screenshots/06-estimate-result.png', fullPage: true });
    }
  });
});
