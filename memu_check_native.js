const fs = require('fs');
const path = require('path');

// Try to load secrets from standard locations
function getSecret(name) {
  const secretPaths = [
    path.join(process.env.HOME, '.openclaw/secrets', name),
    path.join(process.env.HOME, 'openclaw-shared/workspace/.secrets', name),
    path.join('/Volumes/Edrive/Projects/agent-coordination/.secrets', name),
    path.join('/Users/mfethe/openclaw-shared/workspace/.secrets', name) // Added local workspace secrets
  ];
  
  // Try exact filename first
  for (const p of secretPaths) {
    if (fs.existsSync(p)) {
      try { return fs.readFileSync(p, 'utf8').trim(); } catch (e) {}
    }
  }
  
  // Try environment variables
  return process.env[name.toUpperCase()] || process.env[name];
}

async function checkMemU() {
  // Try getting key from JIRAFLOW_API_KEY file or env
  const apiKey = getSecret('jiraflow_api_key') || getSecret('JIRAFLOW_API_KEY');
  const baseUrl = 'https://api-production-86f5.up.railway.app';
  
  console.log('--- MemU Health Check ---');

  // 1. Ready check (Public)
  try {
    const ready = await fetch(`${baseUrl}/ready`);
    console.log(`✅ /ready: ${ready.status} ${ready.statusText}`);
  } catch (error) {
    console.error(`❌ /ready failed: ${error.message}`);
  }

  if (!apiKey) {
    console.error('⚠️ Missing JIRAFLOW_API_KEY (cannot check protected endpoints)');
    // Attempt to locate where it might be
    console.log('Debug: Checked locations for jiraflow_api_key/JIRAFLOW_API_KEY');
    return;
  }

  // 2. Search Text (Protected)
  try {
    const search = await fetch(`${baseUrl}/api/v1/memu/search-text`, {
      method: 'POST',
      headers: { 
        'X-API-Key': apiKey, 
        'Content-Type': 'application/json' 
      },
      body: JSON.stringify({ query: 'test', limit: 1 })
    });
    
    if (search.ok) {
        const data = await search.json();
        console.log(`✅ /memu/search-text: ${search.status} (found ${data.results?.length || 0})`);
    } else {
        console.error(`❌ /memu/search-text failed: ${search.status} ${search.statusText}`);
    }

  } catch (error) {
    console.error(`❌ /memu/search-text fetch error: ${error.message}`);
  }
}

checkMemU();
