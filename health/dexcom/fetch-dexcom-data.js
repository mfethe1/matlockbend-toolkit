#!/usr/bin/env node
// Dexcom Data Fetcher — pulls EGVs, events, calibrations, devices
// Requires valid tokens in ~/.openclaw/secrets/dexcom_token.json
// Auto-refreshes expired access tokens using refresh_token

const https = require('https');
const fs = require('fs');
const path = require('path');

const CONFIG_PATH = path.join(process.env.HOME, '.openclaw/secrets/dexcom.json');
const TOKEN_PATH = path.join(process.env.HOME, '.openclaw/secrets/dexcom_token.json');
const OUTPUT_DIR = path.join(__dirname, 'data');
fs.mkdirSync(OUTPUT_DIR, { recursive: true });

const config = JSON.parse(fs.readFileSync(CONFIG_PATH, 'utf-8'));
let tokens = JSON.parse(fs.readFileSync(TOKEN_PATH, 'utf-8'));

const DEXCOM_BASE = 'https://api.dexcom.com';

async function refreshAccessToken() {
  const body = `client_id=${config.client_id}&client_secret=${config.client_secret}&refresh_token=${tokens.refresh_token}&grant_type=refresh_token&redirect_uri=${encodeURIComponent(config.redirect_uri)}`;
  
  const newTokens = await httpPost(`${DEXCOM_BASE}/v2/oauth2/token`, body, {
    'Content-Type': 'application/x-www-form-urlencoded',
  });
  
  tokens = { ...tokens, ...newTokens };
  fs.writeFileSync(TOKEN_PATH, JSON.stringify(tokens, null, 2));
  console.log('🔄 Access token refreshed');
  return tokens.access_token;
}

async function apiGet(endpoint, params = {}) {
  const qs = new URLSearchParams(params).toString();
  const url = `${DEXCOM_BASE}${endpoint}${qs ? '?' + qs : ''}`;
  
  try {
    return await httpGet(url, { 'Authorization': `Bearer ${tokens.access_token}` });
  } catch (err) {
    if (err.includes && (err.includes('401') || err.includes('invalid_token'))) {
      await refreshAccessToken();
      return await httpGet(url, { 'Authorization': `Bearer ${tokens.access_token}` });
    }
    throw err;
  }
}

(async () => {
  if (!tokens.access_token || tokens.error) {
    console.error('No valid tokens. Run auth-server.js first to authorize.');
    process.exit(1);
  }

  // Date range: last 30 days (Dexcom max per request is 90 days)
  const endDate = new Date();
  const startDate = new Date(endDate - 30 * 24 * 60 * 60 * 1000);
  const dateParams = {
    startDate: startDate.toISOString().slice(0, 19),
    endDate: endDate.toISOString().slice(0, 19),
  };

  const endpoints = [
    { name: 'egvs', path: '/v3/users/self/egvs', desc: 'CGM Glucose Values' },
    { name: 'events', path: '/v3/users/self/events', desc: 'Events (carbs, insulin, exercise)' },
    { name: 'devices', path: '/v3/users/self/devices', desc: 'Connected Devices' },
    { name: 'dataRange', path: '/v3/users/self/dataRange', desc: 'Available Data Range' },
    { name: 'statistics', path: '/v3/users/self/statistics', desc: 'Statistics Summary' },
  ];

  for (const ep of endpoints) {
    try {
      console.log(`Fetching ${ep.desc}...`);
      const params = ep.name === 'devices' || ep.name === 'dataRange' ? {} : dateParams;
      const data = await apiGet(ep.path, params);
      
      const outFile = path.join(OUTPUT_DIR, `${ep.name}_${new Date().toISOString().slice(0, 10)}.json`);
      fs.writeFileSync(outFile, JSON.stringify(data, null, 2));
      
      const recordCount = data.records?.length || data.egvs?.length || data.events?.length || '?';
      console.log(`  ✅ ${ep.desc}: ${recordCount} records → ${outFile}`);
    } catch (err) {
      console.error(`  ❌ ${ep.desc}: ${err}`);
    }
  }

  console.log('\nDone! Data saved to', OUTPUT_DIR);
})();

function httpGet(url, headers) {
  return new Promise((resolve, reject) => {
    const req = https.get(url, { headers }, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        if (res.statusCode >= 400) reject(`${res.statusCode}: ${data.slice(0, 200)}`);
        else {
          try { resolve(JSON.parse(data)); } catch { resolve(data); }
        }
      });
    });
    req.on('error', reject);
  });
}

function httpPost(url, body, headers) {
  return new Promise((resolve, reject) => {
    const parsed = new URL(url);
    const req = https.request({
      hostname: parsed.hostname,
      path: parsed.pathname,
      method: 'POST',
      headers: { ...headers, 'Content-Length': Buffer.byteLength(body) },
    }, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        if (res.statusCode >= 400) reject(`${res.statusCode}: ${data.slice(0, 200)}`);
        else {
          try { resolve(JSON.parse(data)); } catch { resolve(data); }
        }
      });
    });
    req.on('error', reject);
    req.write(body);
    req.end();
  });
}
