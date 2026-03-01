
import { siteOverview } from './scripts/src/index.js';

(async () => {
  console.log('Running GA4 siteOverview check...');
  try {
    const data = await siteOverview('7d');
    console.log('Successfully fetched GA4 data:', JSON.stringify(data, null, 2).substring(0, 200) + '...');
  } catch (error) {
    console.error('Error fetching GA4 data:', error);
    process.exit(1);
  }
})();
