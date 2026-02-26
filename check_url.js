const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  const url = process.argv[2] || 'https://buildbid.app';
  console.log(`Testing URL: ${url}`);
  try {
    const response = await page.goto(url);
    console.log(`Status: ${response.status()}`);
    if (response.status() === 404) {
      console.log('Detected 404 Error');
    }
    await browser.close();
  } catch (error) {
    console.error(`Error: ${error.message}`);
    process.exit(1);
  }
})();
