#!/usr/bin/env node
// Glooko Data Downloader - Playwright script
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

const DOWNLOAD_DIR = path.join(__dirname, 'downloads');
fs.mkdirSync(DOWNLOAD_DIR, { recursive: true });

// Load credentials
require('dotenv').config({ path: path.join(process.env.HOME, '.openclaw/secrets/glooko.env') });
const EMAIL = process.env.GLOOKO_EMAIL;
const PASSWORD = process.env.GLOOKO_PASSWORD;

if (!EMAIL || !PASSWORD) {
  console.error('Missing GLOOKO_EMAIL or GLOOKO_PASSWORD in ~/.openclaw/secrets/glooko.env');
  process.exit(1);
}

(async () => {
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({ acceptDownloads: true });
  const page = await context.newPage();

  try {
    // 1. Navigate to login
    console.log('Navigating to Glooko login...');
    await page.goto('https://us.my.glooko.com/users/sign_in?locale=en', { waitUntil: 'networkidle', timeout: 30000 });

    // 2. Dismiss cookie consent
    const acceptBtn = await page.$('#onetrust-accept-btn-handler');
    if (acceptBtn) {
      console.log('Dismissing cookie consent...');
      await acceptBtn.click();
      await page.waitForTimeout(1000);
    }
    // Force remove overlay
    await page.evaluate(() => {
      document.querySelectorAll('#onetrust-consent-sdk, .onetrust-pc-dark-filter').forEach(el => el.remove());
    });

    // 3. Fill login - Glooko uses generic textboxes with aria labels
    console.log('Logging in...');
    await page.getByLabel('Email (Username)').fill(EMAIL);
    await page.getByLabel('Password').fill(PASSWORD);
    await page.getByRole('button', { name: 'Log In', exact: true }).click();

    // Wait for dashboard
    await page.waitForURL('**/!(sign_in)**', { timeout: 30000 }).catch(() => {});
    console.log('Current URL:', page.url());

    if (page.url().includes('sign_in')) {
      console.error('LOGIN FAILED - still on sign_in page');
      await page.screenshot({ path: path.join(DOWNLOAD_DIR, 'login-failed.png') });
      process.exit(1);
    }

    console.log('Login successful!');

    // 4. Click Export to CSV button
    console.log('Opening CSV export dialog...');
    await page.getByTestId('button-export-to-csv-export').waitFor({ state: 'visible', timeout: 5000 }).catch(() => {});
    
    // Click the export button on the dashboard
    const exportBtn = await page.$('button.ExportToCSVButton_exportToCSVIconContainer, [class*="exportToCSV"]');
    if (exportBtn) {
      await exportBtn.click();
    } else {
      await page.getByText('Export to CSV').click();
    }
    await page.waitForTimeout(2000);

    // 5. Set up download listener and click Export in the dialog
    console.log('Triggering CSV export...');
    const downloadPromise = page.waitForEvent('download', { timeout: 30000 });
    await page.getByTestId('button-export-to-csv-export').click();

    const download = await downloadPromise;
    const suggestedName = download.suggestedFilename() || `glooko-export-${new Date().toISOString().slice(0,10)}.csv`;
    const filePath = path.join(DOWNLOAD_DIR, suggestedName);
    await download.saveAs(filePath);
    console.log(`✅ Downloaded: ${filePath}`);

    // Show file stats
    const stats = fs.statSync(filePath);
    console.log(`   Size: ${(stats.size / 1024).toFixed(1)} KB`);

    // Preview first few lines
    const content = fs.readFileSync(filePath, 'utf-8');
    const lines = content.split('\n');
    console.log(`   Lines: ${lines.length}`);
    console.log(`   Header: ${lines[0]}`);
    if (lines.length > 1) console.log(`   First row: ${lines[1]}`);

  } catch (err) {
    console.error('Error:', err.message);
    await page.screenshot({ path: path.join(DOWNLOAD_DIR, 'error.png') }).catch(() => {});
    process.exit(1);
  } finally {
    await browser.close();
  }
})();
