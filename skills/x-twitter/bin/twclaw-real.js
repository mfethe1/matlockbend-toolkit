#!/usr/bin/env node
/**
 * twclaw-real.js — Real Twitter/X posting CLI using OAuth 1.0a
 * Usage:
 *   twclaw-real tweet "Hello world"
 *   twclaw-real auth-check
 */

const https = require('https');
const crypto = require('crypto');

const args = process.argv.slice(2);
const command = args[0];
const text = args.slice(1).join(' ');

// OAuth 1.0a credentials from env
const CONSUMER_KEY = process.env.TWITTER_API_KEY;
const CONSUMER_SECRET = process.env.TWITTER_API_SECRET;
const ACCESS_TOKEN = process.env.TWITTER_ACCESS_TOKEN;
const ACCESS_SECRET = process.env.TWITTER_ACCESS_TOKEN_SECRET;
const BEARER = process.env.TWITTER_BEARER_TOKEN;

function percentEncode(str) {
  return encodeURIComponent(str).replace(/[!'()*]/g, c => '%' + c.charCodeAt(0).toString(16).toUpperCase());
}

function generateOAuthHeader(method, url, params = {}) {
  const oauthParams = {
    oauth_consumer_key: CONSUMER_KEY,
    oauth_nonce: crypto.randomBytes(16).toString('hex'),
    oauth_signature_method: 'HMAC-SHA1',
    oauth_timestamp: Math.floor(Date.now() / 1000).toString(),
    oauth_token: ACCESS_TOKEN,
    oauth_version: '1.0',
  };

  const allParams = { ...oauthParams, ...params };
  const sortedKeys = Object.keys(allParams).sort();
  const paramString = sortedKeys.map(k => `${percentEncode(k)}=${percentEncode(allParams[k])}`).join('&');
  const baseString = `${method}&${percentEncode(url)}&${percentEncode(paramString)}`;
  const signingKey = `${percentEncode(CONSUMER_SECRET)}&${percentEncode(ACCESS_SECRET)}`;
  const signature = crypto.createHmac('sha1', signingKey).update(baseString).digest('base64');
  oauthParams.oauth_signature = signature;

  const header = 'OAuth ' + Object.keys(oauthParams).sort().map(k => `${percentEncode(k)}="${percentEncode(oauthParams[k])}"`).join(', ');
  return header;
}

function request(method, url, headers, body) {
  return new Promise((resolve, reject) => {
    const u = new URL(url);
    const opts = {
      hostname: u.hostname,
      path: u.pathname + u.search,
      method,
      headers: { ...headers, 'User-Agent': 'twclaw/1.0' },
    };
    const req = https.request(opts, res => {
      let data = '';
      res.on('data', c => data += c);
      res.on('end', () => resolve({ status: res.statusCode, body: data }));
    });
    req.on('error', reject);
    if (body) req.write(body);
    req.end();
  });
}

async function tweet(text) {
  if (!CONSUMER_KEY || !ACCESS_TOKEN) {
    console.error('Missing OAuth 1.0a credentials. Set TWITTER_API_KEY, TWITTER_API_SECRET, TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_TOKEN_SECRET');
    process.exit(1);
  }
  const url = 'https://api.twitter.com/2/tweets';
  const bodyStr = JSON.stringify({ text });
  const auth = generateOAuthHeader('POST', url);
  const res = await request('POST', url, {
    'Authorization': auth,
    'Content-Type': 'application/json',
    'Content-Length': Buffer.byteLength(bodyStr),
  }, bodyStr);
  
  if (res.status === 201 || res.status === 200) {
    const data = JSON.parse(res.body);
    console.log(`✅ Tweet posted! ID: ${data.data?.id}`);
    console.log(`   https://x.com/i/web/status/${data.data?.id}`);
  } else {
    console.error(`❌ Failed (${res.status}): ${res.body}`);
    process.exit(1);
  }
}

async function authCheck() {
  if (!BEARER) {
    console.error('Missing TWITTER_BEARER_TOKEN');
    process.exit(1);
  }
  const res = await request('GET', 'https://api.twitter.com/2/users/me', {
    'Authorization': `Bearer ${BEARER}`,
  });
  if (res.status === 200) {
    const data = JSON.parse(res.body);
    console.log(`✅ Authenticated as @${data.data?.username} (${data.data?.name})`);
  } else {
    // Try OAuth 1.0a
    if (CONSUMER_KEY && ACCESS_TOKEN) {
      const url = 'https://api.twitter.com/2/users/me';
      const auth = generateOAuthHeader('GET', url);
      const res2 = await request('GET', url, { 'Authorization': auth });
      if (res2.status === 200) {
        const data = JSON.parse(res2.body);
        console.log(`✅ Authenticated (OAuth 1.0a) as @${data.data?.username} (${data.data?.name})`);
      } else {
        console.error(`❌ Auth failed (${res2.status}): ${res2.body}`);
        process.exit(1);
      }
    } else {
      console.error(`❌ Auth failed (${res.status}): ${res.body}`);
      process.exit(1);
    }
  }
}

async function search(query) {
  if (!BEARER) { console.error('Missing TWITTER_BEARER_TOKEN'); process.exit(1); }
  const url = `https://api.twitter.com/2/tweets/search/recent?query=${encodeURIComponent(query)}&max_results=10&tweet.fields=created_at,public_metrics,author_id`;
  const res = await request('GET', url, { 'Authorization': `Bearer ${BEARER}` });
  if (res.status === 200) {
    const data = JSON.parse(res.body);
    if (data.data) {
      data.data.forEach(t => {
        console.log(`[${t.created_at}] ${t.text.substring(0, 120)}`);
        if (t.public_metrics) console.log(`  ❤️ ${t.public_metrics.like_count} 🔁 ${t.public_metrics.retweet_count}`);
      });
    } else {
      console.log('No results found.');
    }
  } else {
    console.error(`❌ Search failed (${res.status}): ${res.body}`);
  }
}

(async () => {
  switch (command) {
    case 'tweet': await tweet(text); break;
    case 'auth-check': await authCheck(); break;
    case 'search': await search(text); break;
    default:
      console.log('Usage: twclaw-real <tweet|auth-check|search> [text]');
  }
})();
