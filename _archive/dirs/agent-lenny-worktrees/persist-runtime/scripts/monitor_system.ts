import { chromium, type Page, type Browser } from 'playwright';
import * as fs from 'fs';

// Config
const BASE_URL = process.env.BASE_URL || 'https://buildbid.app';
const HEADLESS = process.env.HEADLESS !== 'false';

// Report Container
interface TestResult {
  step: string;
  status: 'passed' | 'failed';
  durationMs: number;
  error?: string;
  screenshot?: string;
}

const results: TestResult[] = [];

async function runTestStep(
  page: Page,
  stepName: string,
  action: () => Promise<void>
) {
  const start = Date.now();
  console.log(`[TEST] Starting Step: ${stepName}...`);
  try {
    await action();
    const duration = Date.now() - start;
    console.log(`[TEST] ✅ Passed: ${stepName} (${duration}ms)`);
    results.push({ step: stepName, status: 'passed', durationMs: duration });
  } catch (error: any) {
    const duration = Date.now() - start;
    console.error(`[TEST] ❌ Failed: ${stepName} (${duration}ms)`);
    console.error(error.message);
    
    // Capture failure screenshot
    const screenshotPath = `failure-${stepName.replace(/\s+/g, '-')}-${Date.now()}.png`;
    await page.screenshot({ path: screenshotPath });
    console.log(`[TEST] Screenshot saved to ${screenshotPath}`);

    results.push({
      step: stepName,
      status: 'failed',
      durationMs: duration,
      error: error.message,
      screenshot: screenshotPath,
    });
    
    // Rethrow to stop test
    throw error;
  }
}

async function main() {
  console.log(`[MONITOR] Starting BuildBid System Check on ${BASE_URL}`);
  let browser: Browser | null = null;
  
  try {
    browser = await chromium.launch({ headless: HEADLESS });
    const context = await browser.newContext();
    const page = await context.newPage();

    // 1. Landing Page Load
    await runTestStep(page, 'Load Landing Page', async () => {
      await page.goto(BASE_URL);
      await page.waitForSelector('text=BuildBid');
      await page.waitForSelector('text=Sign In');
    });

    // 2. Navigation to Login
    await runTestStep(page, 'Navigate to Login', async () => {
      await page.click('text=Sign In');
      await page.waitForURL('**/login');
      await page.waitForSelector('text=Sign in to BuildBid');
    });

    // 3. UI Element Check (Login Page)
    await runTestStep(page, 'Verify Login UI Elements', async () => {
      await page.waitForSelector('button:has-text("Continue with Google")');
      await page.waitForSelector('button[title="Microsoft sign-in coming soon"]');
      await page.waitForSelector('input[type="email"]');
      await page.waitForSelector('button:has-text("Send Magic Link")');
    });

    // 4. Test Magic Link Email Validation (Client-Side)
    await runTestStep(page, 'Test Magic Link Email Validation', async () => {
      await page.fill('input[type="email"]', 'invalid-email');
      const isValid = await page.$eval('input[type="email"]', (el: HTMLInputElement) => el.checkValidity());
      if (isValid) throw new Error("Invalid email should fail HTML5 validation");
    });

    // 5. API Health Check
    await runTestStep(page, 'Verify /api/health returns 200', async () => {
      const response = await page.goto('https://buildbid.app/api/health');
      if (!response || response.status() !== 200) throw new Error(`Expected 200, got ${response?.status()}`);
    });

    // 6. Protected routes redirect unauthenticated users
    await runTestStep(page, 'Protected /dashboard redirects to /login', async () => {
      await page.goto('https://buildbid.app/dashboard');
      await page.waitForURL('**/login**', { timeout: 10000 });
    });

    await runTestStep(page, 'Protected /upload redirects to /login', async () => {
      await page.goto('https://buildbid.app/upload');
      await page.waitForURL('**/login**', { timeout: 10000 });
    });

    // 7. Demo page loads
    await runTestStep(page, 'Verify /demo page loads', async () => {
      const response = await page.goto('https://buildbid.app/demo');
      if (!response || response.status() === 404) throw new Error(`Demo page returned ${response?.status()}`);
      if (!page.url().includes('/demo')) throw new Error(`Expected /demo, got ${page.url()}`);
      await page.waitForSelector('[data-testid="demo-header"]', { timeout: 10000 });
    });

    console.log('[MONITOR] ✅ All checks passed successfully.');

  } catch (err) {
    console.error('[MONITOR] 🚨 System Check Failed');
    process.exit(1);
  } finally {
    if (browser) await browser.close();
    
    // Write report
    fs.writeFileSync(
      'monitor_report.json',
      JSON.stringify({ timestamp: new Date().toISOString(), results }, null, 2)
    );
  }
}

main();
