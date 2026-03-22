import { chromium } from 'playwright';

async function main() {
  const url = process.argv[2];
  if (!url) {
    console.error("Usage: tsx link-validator.ts <url>");
    process.exit(1);
  }

  console.log(`Navigating to ${url}...`);
  const browser = await chromium.launch();
  const page = await browser.newPage();
  
  try {
    const response = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 15000 });
    const status = response?.status();
    
    if (status === 200) {
      console.log(`✅ SUCCESS: ${url} returned 200 OK.`);
      const title = await page.title();
      console.log(`Page Title: ${title}`);
      process.exit(0);
    } else {
      console.error(`❌ FAILED: ${url} returned status ${status}.`);
      process.exit(1);
    }
  } catch (error) {
    console.error(`❌ ERROR: Failed to load ${url}`);
    console.error(error);
    process.exit(1);
  } finally {
    await browser.close();
  }
}

main();
