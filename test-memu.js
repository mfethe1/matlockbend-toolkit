const https = require('https');
const fs = require('fs');

const API_KEY = fs.readFileSync(require('os').homedir() + '/.openclaw/secrets/memu_api_key', 'utf8').trim();
const BASE_URL = 'https://api-production-86f5.up.railway.app';

function request(path, method = 'GET', data = null) {
  return new Promise((resolve, reject) => {
    const url = new URL(path, BASE_URL);
    const options = {
      method,
      headers: {
        'X-API-Key': API_KEY,
        'Content-Type': 'application/json',
      },
    };
    const req = https.request(url, options, (res) => {
      let body = '';
      res.on('data', (chunk) => body += chunk);
      res.on('end', () => resolve({ status: res.statusCode, body }));
    });
    req.on('error', reject);
    if (data) req.write(JSON.stringify(data));
    req.end();
  });
}

async function run() {
  console.log('Testing /api/v1/health...');
  const h1 = await request('/api/v1/health');
  console.log(h1.status, h1.body);

  console.log('Testing /api/v1/memu/health...');
  const h2 = await request('/api/v1/memu/health');
  console.log(h2.status, h2.body);
  
  console.log('Testing /api/v1/memu/search...');
  const s1 = await request('/api/v1/memu/search', 'POST', { query: 'test' });
  console.log(s1.status, s1.body.substring(0, 100));
}

run().catch(console.error);
