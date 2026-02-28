const fs = require('fs');
const path = require('path');
const https = require('https');

// Try to load secrets from standard locations
function getSecret(name) {
  const secretPaths = [
    path.join(process.env.HOME, '.openclaw/secrets', name),
    path.join(process.env.HOME, 'openclaw-shared/workspace/.secrets', name),
    path.join('/Volumes/Edrive/Projects/agent-coordination/.secrets', name)
  ];
  
  for (const p of secretPaths) {
    if (fs.existsSync(p)) {
      return fs.readFileSync(p, 'utf8').trim();
    }
  }
  return process.env[name.toUpperCase()] || process.env[name];
}

async function checkMemU() {
  const apiKey = getSecret('jiraflow_api_key') || getSecret('JIRAFLOW_API_KEY') || getSecret('memu_api_key') || getSecret('MEMU_API_KEY');
  const baseUrl = 'https://api-production-86f5.up.railway.app';
  
  if (!apiKey) {
    console.error('❌ Missing JIRAFLOW_API_KEY');
    process.exit(1);
  }

  console.log(`Using API Key: ${apiKey.substring(0, 4)}...`);

  try {
    // 1. Ready check
    const readyRes = await fetch(`${baseUrl}/ready`);
    console.log(`✅ /ready: ${readyRes.status}`);

    // 2. Search Text
    const searchRes = await fetch(`${baseUrl}/api/v1/memu/search-text`, {
        method: 'POST',
        headers: { 'X-API-Key': apiKey, 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: 'test', limit: 1 })
    });
    console.log(`✅ /memu/search-text: ${searchRes.status}`);
    if (searchRes.ok) {
        const data = await searchRes.json();
        console.log(`   Found: ${data.length || 0} results`);
    } else {
        console.log(`   Error: ${await searchRes.text()}`);
    }

  } catch (error) {
    console.error('❌ MemU Check Failed:', error);
  }
}

checkMemU();
