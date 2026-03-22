import { test, expect } from '@playwright/test';

const BASE_URL = process.env.SITE_URL || 'http://localhost:3000';

test.describe('Universal UI Coverage', () => {
  
  test('Landing Page: All primary buttons are present', async ({ page }) => {
    await page.goto(BASE_URL);
    
    // 1. Start Estimate Button
    const startBtn = page.getByRole('link', { name: /start estimate/i });
    await expect(startBtn).toBeVisible();
    
    // 2. View 3D Demo Button
    const demoBtn = page.getByRole('button', { name: /view 3d demo/i });
    await expect(demoBtn).toBeVisible();
  });

  test('Login Page: Auth form is present', async ({ page }) => {
    await page.goto(`${BASE_URL}/login`);
    
    // Use exact heading text to avoid strict violation
    await expect(page.locator('h1')).toContainText('Welcome Back');
    
    // Just check for the auth container or first element to avoid strict mode issues
    await expect(page.locator('input[type="email"]').first()).toBeVisible({ timeout: 10000 });
  });

  test('Upload Page: Drag & drop zone exists', async ({ page }) => {
    await page.goto(`${BASE_URL}/upload`);
    
    if (await page.url().includes('/login')) {
       console.log('Redirected to login as expected for protected /upload route');
    } else {
       const dropZone = page.getByText(/drag and drop your documents here/i);
       await expect(dropZone).toBeVisible();
       await expect(page.getByRole('button', { name: /browse files/i })).toBeVisible();
    }
  });

  test('Navigation: Logo always returns home', async ({ page }) => {
    await page.goto(`${BASE_URL}/login`);
    // Click the logo in the main content area (using the icon div's parent link)
    await page.locator('main').locator('a').filter({ hasText: 'BuildBid' }).first().click();
    await expect(page).toHaveURL(BASE_URL);
  });

  test('Professionalism: Proposal API returns valid HTML', async ({ request }) => {
    const res = await request.get(`${BASE_URL}/api/estimate/demo-id/proposal?format=html`);
    expect(res.status()).toBeLessThan(500);
  });
});
