#!/usr/bin/env node

const fs = require('fs');
const path = require('path');
const https = require('https');

// Helper for https requests (native)
function httpsRequest(url, options = {}, data = null) {
  return new Promise((resolve, reject) => {
    const req = https.request(url, options, (res) => {
      let body = '';
      res.on('data', chunk => body += chunk);
      res.on('end', () => resolve({ 
        statusCode: res.statusCode, 
        statusMessage: res.statusMessage, 
        body,
        ok: res.statusCode >= 200 && res.statusCode < 300 
      }));
    });
    req.on('error', reject);
    if (data) req.write(data);
    req.end();
  });
}

// Try to load secrets from standard locations
function getSecret(name) {
  const secretPaths = [
    path.join(process.env.HOME, '.openclaw/secrets', name),
    path.join(process.env.HOME, 'openclaw-shared/workspace/.secrets', name),
    path.join('/Volumes/Edrive/Projects/agent-coordination/.secrets', name),
    path.join('/Users/mfethe/openclaw-shared/workspace/.secrets', name)
  ];
  
  for (const p of secretPaths) {
    if (fs.existsSync(p)) {
      try { return fs.readFileSync(p, 'utf8').trim(); } catch (e) {}
    }
  }
  
  return process.env[name.toUpperCase()] || process.env[name];
}

async function checkMemU() {
  const apiKey = getSecret('jiraflow_api_key') || 
                 getSecret('JIRAFLOW_API_KEY') || 
                 getSecret('memu_api_key') || 
                 getSecret('MEMU_API_KEY');
                 
  const baseUrl = 'https://api-production-86f5.up.railway.app';
  
  console.log('--- MemU Health Check ---');

  // 1. Ready check (Public)
  try {
    const ready = await httpsRequest(`${baseUrl}/ready`);
    if (ready.ok) {
        console.log(`✅ /ready: ${ready.statusCode} ${ready.statusMessage}`);
    } else {
        console.error(`❌ /ready failed: ${ready.statusCode} ${ready.statusMessage}`);
    }
  } catch (error) {
    console.error(`❌ /ready failed (network error): ${error.message}`);
  }

  if (!apiKey) {
    console.error('⚠️ Missing MEMU/JIRAFLOW API Key (cannot check protected endpoints)');
    return;
  }

  // 2. Search Text (Protected)
  try {
    const search = await httpsRequest(`${baseUrl}/api/v1/memu/search-text`, {
      method: 'POST',
      headers: { 
        'X-API-Key': apiKey, 
        'Content-Type': 'application/json' 
      }
    }, JSON.stringify({ query: 'health_check_probe', limit: 1 }));
    
    if (search.ok) {
        let count = 0;
        try { count = JSON.parse(search.body).results?.length || 0; } catch(e) {}
        console.log(`✅ /memu/search-text: ${search.statusCode} (found ${count} results)`);
    } else {
        console.error(`❌ /memu/search-text failed: ${search.statusCode} ${search.statusMessage}`);
    }

  } catch (error) {
    console.error(`❌ /memu/search-text fetch error: ${error.message}`);
  }
}

checkMemU();
