const http = require('http');
const https = require('https');
const crypto = require('crypto');
const url = require('url');

const CLIENT_ID = 'am1YSUI0QnFnc284VVU1emc1OXM6MTpjaQ';
const CLIENT_SECRET = 'Eob98rPPn71VUoYfI8H2ZasWB-udJCEonLEh8e1MUSzQaYmpmP';
const REDIRECT_URI = 'http://localhost:3000';

const verifier = crypto.randomBytes(32).toString('base64url');
const challenge = crypto.createHash('sha256').update(verifier).digest('base64url');
const state = crypto.randomBytes(16).toString('hex');

const authUrl = `https://twitter.com/i/oauth2/authorize?response_type=code&client_id=${CLIENT_ID}&redirect_uri=${encodeURIComponent(REDIRECT_URI)}&scope=tweet.read%20tweet.write%20users.read%20offline.access&state=${state}&code_challenge=${challenge}&code_challenge_method=S256`;

const server = http.createServer((req, res) => {
  const parsed = url.parse(req.url, true);
  const code = parsed.query.code;
  
  if (!code) {
    res.writeHead(400);
    res.end('No code received');
    return;
  }

  console.log('Auth code received! Exchanging for token...');

  const body = new URLSearchParams({
    code: code,
    grant_type: 'authorization_code',
    redirect_uri: REDIRECT_URI,
    code_verifier: verifier,
    client_id: CLIENT_ID
  }).toString();

  const auth = Buffer.from(`${CLIENT_ID}:${CLIENT_SECRET}`).toString('base64');

  const tokenReq = https.request({
    hostname: 'api.twitter.com',
    path: '/2/oauth2/token',
    method: 'POST',
    headers: {
      'Content-Type': 'application/x-www-form-urlencoded',
      'Authorization': `Basic ${auth}`,
      'Content-Length': Buffer.byteLength(body)
    }
  }, (tokenRes) => {
    let data = '';
    tokenRes.on('data', c => data += c);
    tokenRes.on('end', () => {
      console.log('\n=== TOKEN RESPONSE ===');
      console.log(data);
      console.log('======================\n');
      res.writeHead(200, {'Content-Type': 'text/html'});
      res.end('<h1>Success! You can close this tab.</h1><p>Token received. Check the terminal.</p>');
      setTimeout(() => { server.close(); process.exit(0); }, 2000);
    });
  });
  tokenReq.write(body);
  tokenReq.end();
});

server.listen(3000, () => {
  console.log('\nListening on http://localhost:3000');
  console.log('\nOpen this URL in your browser:\n');
  console.log(authUrl);
  console.log('\nWaiting for authorization...\n');
});
