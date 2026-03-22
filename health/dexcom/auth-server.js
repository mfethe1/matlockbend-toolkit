#!/usr/bin/env node
// Dexcom OAuth2 Authorization Flow
// Run this once to get tokens, then use refresh_token for ongoing access
// Usage: node auth-server.js
// Then open the URL it prints in your browser

const http = require('http');
const https = require('https');
const fs = require('fs');
const path = require('path');
const url = require('url');

const CONFIG_PATH = path.join(process.env.HOME, '.openclaw/secrets/dexcom.json');
const TOKEN_PATH = path.join(process.env.HOME, '.openclaw/secrets/dexcom_token.json');
const config = JSON.parse(fs.readFileSync(CONFIG_PATH, 'utf-8'));

const PORT = 8080;
// Use api.dexcom.com for production, sandbox.api.dexcom.com for sandbox
const DEXCOM_BASE = 'https://api.dexcom.com';

const authUrl = `${DEXCOM_BASE}/v2/oauth2/login?client_id=${config.client_id}&redirect_uri=${encodeURIComponent(config.redirect_uri)}&response_type=code&scope=offline_access`;

console.log('\n=== Dexcom OAuth2 Authorization ===');
console.log('\nOpen this URL in your browser:\n');
console.log(authUrl);
console.log('\nWaiting for callback on port', PORT, '...\n');

const server = http.createServer(async (req, res) => {
  const parsed = url.parse(req.url, true);
  
  if (parsed.pathname === '/callback' && parsed.query.code) {
    const code = parsed.query.code;
    console.log('Received auth code:', code.slice(0, 10) + '...');
    
    // Exchange code for tokens
    const tokenData = `client_id=${config.client_id}&client_secret=${config.client_secret}&code=${code}&grant_type=authorization_code&redirect_uri=${encodeURIComponent(config.redirect_uri)}`;
    
    try {
      const tokenResponse = await fetchToken(tokenData);
      fs.writeFileSync(TOKEN_PATH, JSON.stringify(tokenResponse, null, 2));
      console.log('✅ Tokens saved to', TOKEN_PATH);
      console.log('   access_token expires in:', tokenResponse.expires_in, 'seconds');
      
      res.writeHead(200, { 'Content-Type': 'text/html' });
      res.end('<h1>✅ Dexcom Authorization Successful!</h1><p>You can close this window. Tokens have been saved.</p>');
    } catch (err) {
      console.error('Token exchange failed:', err);
      res.writeHead(500, { 'Content-Type': 'text/html' });
      res.end(`<h1>❌ Token Exchange Failed</h1><pre>${err}</pre>`);
    }
    
    setTimeout(() => { server.close(); process.exit(0); }, 1000);
  } else {
    res.writeHead(404);
    res.end('Not found');
  }
});

server.listen(PORT);

function fetchToken(body) {
  return new Promise((resolve, reject) => {
    const req = https.request(`${DEXCOM_BASE}/v2/oauth2/token`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
        'Content-Length': Buffer.byteLength(body),
      },
    }, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        try {
          const parsed = JSON.parse(data);
          if (parsed.error) reject(JSON.stringify(parsed));
          else resolve(parsed);
        } catch (e) { reject(data); }
      });
    });
    req.on('error', reject);
    req.write(body);
    req.end();
  });
}
