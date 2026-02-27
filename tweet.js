#!/usr/bin/env node
// Usage: node tweet.js "Your tweet text here"
// Handles OAuth 2.0 user token with auto-refresh
const https = require('https');
const fs = require('fs');

const TOKEN_FILE = '/tmp/x-current-token.json';
const CLIENT_ID = 'am1YSUI0QnFnc284VVU1emc1OXM6MTpjaQ';
const CLIENT_SECRET = 'Eob98rPPn71VUoYfI8H2ZasWB-udJCEonLEh8e1MUSzQaYmpmP';

let accessToken, refreshToken;
try {
  const saved = JSON.parse(fs.readFileSync(TOKEN_FILE, 'utf8'));
  accessToken = saved.access_token;
  refreshToken = saved.refresh_token;
} catch(e) {
  accessToken = 'c2JuOFcyMm1MZ3BTUC1BNXQwdU1ENGE4QlVIY2xXUzJGMTFNV2U1YWhPYmxJOjE3NzEyMDk4NDczNTM6MTowOmF0OjE';
  refreshToken = 'b3NQSm5mM3lEelZ1STJ1ZFhseG1uWE8xejU4NGZjQ1N0N01ZSkZlRk9BUE5COjE3NzEyMDk4NDczNTQ6MToxOnJ0OjE';
}

const tweetText = process.argv[2];
if (!tweetText) { console.error('Usage: node tweet.js "tweet text"'); process.exit(1); }

function httpReq(opts, body) {
  return new Promise((resolve, reject) => {
    const req = https.request(opts, res => {
      let data = ''; res.on('data', c => data += c);
      res.on('end', () => resolve({ status: res.statusCode, body: data }));
    });
    req.on('error', reject);
    if (body) req.write(body);
    req.end();
  });
}

async function refreshAccessToken() {
  const body = new URLSearchParams({
    grant_type: 'refresh_token', refresh_token: refreshToken, client_id: CLIENT_ID
  }).toString();
  const auth = Buffer.from(CLIENT_ID + ':' + CLIENT_SECRET).toString('base64');
  const res = await httpReq({
    hostname: 'api.twitter.com', path: '/2/oauth2/token', method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded', 'Authorization': 'Basic ' + auth, 'Content-Length': Buffer.byteLength(body) }
  }, body);
  const data = JSON.parse(res.body);
  if (data.access_token) {
    accessToken = data.access_token;
    refreshToken = data.refresh_token || refreshToken;
    fs.writeFileSync(TOKEN_FILE, JSON.stringify({ access_token: accessToken, refresh_token: refreshToken }));
    console.log('Token refreshed');
  } else {
    console.error('Refresh failed:', res.body);
  }
  return data;
}

async function postTweet(text) {
  const body = JSON.stringify({ text });
  const res = await httpReq({
    hostname: 'api.twitter.com', path: '/2/tweets', method: 'POST',
    headers: { 'Authorization': 'Bearer ' + accessToken, 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(body) }
  }, body);
  
  if (res.status === 401) {
    console.log('Token expired, refreshing...');
    await refreshAccessToken();
    const retry = await httpReq({
      hostname: 'api.twitter.com', path: '/2/tweets', method: 'POST',
      headers: { 'Authorization': 'Bearer ' + accessToken, 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(body) }
    }, body);
    return retry;
  }
  return res;
}

postTweet(tweetText).then(r => {
  console.log('Status:', r.status);
  console.log(r.body);
}).catch(console.error);
