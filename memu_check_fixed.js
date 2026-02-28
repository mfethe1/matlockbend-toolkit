const axios = require('axios');
const fs = require('fs');
const path = require('path');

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
  const apiKey = getSecret('jiraflow_api_key') || getSecret('JIRAFLOW_API_KEY');
  const baseUrl = 'https://api-production-86f5.up.railway.app';
  
  if (!apiKey) {
    console.error('❌ Missing JIRAFLOW_API_KEY');
    process.exit(1);
  }

  console.log(`Using API Key: ${apiKey.substring(0, 4)}...`);

  try {
    // 1. Ready check
    const ready = await axios.get(`${baseUrl}/ready`);
    console.log(`✅ /ready: ${ready.status}`);

    // 2. Search Text
    const search = await axios.post(
      `${baseUrl}/api/v1/memu/search-text`, 
      { query: 'test', limit: 1 },
      { headers: { 'X-API-Key': apiKey, 'Content-Type': 'application/json' } }
    );
    console.log(`✅ /memu/search-text: ${search.status} (found ${search.data.results?.length || 0})`);

    // 3. Vector Search (mock vector)
    // checking if endpoint exists/auth works, not vector correctness
    try {
        const vectorSearch = await axios.post(
        `${baseUrl}/api/v1/memu/search`, 
        { vector: Array(1536).fill(0.1), limit: 1 },
        { headers: { 'X-API-Key': apiKey, 'Content-Type': 'application/json' } }
        );
        console.log(`✅ /memu/search: ${vectorSearch.status}`);
    } catch (err) {
         console.log(`⚠️ /memu/search failed (might need real vector): ${err.message}`);
    }

  } catch (error) {
    console.error('❌ MemU Check Failed:', error.response ? error.response.data : error.message);
    if (error.response?.status === 401) {
        console.error("Auth failed. Key might be invalid.");
    }
  }
}

checkMemU();
