const http = require('http');
const { TelegramClient } = require('telegram');
const { StringSession } = require('telegram/sessions');

const API_ID = 39397348;
const API_HASH = '6bf02cc41a1a8f27e7479579e1b6dd00';
const PORT = 3457;

let pendingResolve = null;
let authState = 'idle'; // idle, waiting_code, waiting_2fa, done
let sessionString = null;

const HTML = (body) => `<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{font-family:-apple-system,system-ui;max-width:400px;margin:40px auto;padding:20px}
input,button{font-size:18px;padding:12px;width:100%;margin:8px 0;box-sizing:border-box;border-radius:8px}
input{border:2px solid #ccc}button{background:#007AFF;color:white;border:none;cursor:pointer}
.status{padding:16px;border-radius:8px;margin:16px 0;background:#f0f0f0}
h1{font-size:24px}</style></head><body>${body}</body></html>`;

const server = http.createServer((req, res) => {
  const url = new URL(req.url, `http://localhost:${PORT}`);

  if (req.method === 'GET' && url.pathname === '/') {
    if (authState === 'done') {
      res.writeHead(200, { 'Content-Type': 'text/html' });
      return res.end(HTML(`<h1>✅ Authenticated!</h1><div class="status">Session string saved. You can close this page.</div><pre style="word-break:break-all;font-size:10px">${sessionString}</pre>`));
    }
    if (authState === 'waiting_code') {
      res.writeHead(200, { 'Content-Type': 'text/html' });
      return res.end(HTML(`<h1>📱 Enter Telegram Code</h1><form method="POST" action="/code"><input name="code" type="number" placeholder="12345" autofocus><button type="submit">Submit</button></form>`));
    }
    if (authState === 'waiting_2fa') {
      res.writeHead(200, { 'Content-Type': 'text/html' });
      return res.end(HTML(`<h1>🔐 Enter 2FA Password</h1><form method="POST" action="/code"><input name="code" type="password" placeholder="Password" autofocus><button type="submit">Submit</button></form>`));
    }
    res.writeHead(200, { 'Content-Type': 'text/html' });
    return res.end(HTML(`<h1>⏳ Starting auth...</h1><div class="status">Requesting code from Telegram...</div><script>setTimeout(()=>location.reload(),2000)</script>`));
  }

  if (req.method === 'POST' && url.pathname === '/code') {
    let body = '';
    req.on('data', c => body += c);
    req.on('end', () => {
      const code = new URLSearchParams(body).get('code');
      if (pendingResolve && code) {
        pendingResolve(code);
        pendingResolve = null;
      }
      res.writeHead(302, { Location: '/' });
      res.end();
    });
    return;
  }

  if (req.method === 'GET' && url.pathname === '/session') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    return res.end(JSON.stringify({ done: authState === 'done', session: sessionString }));
  }

  res.writeHead(404);
  res.end('Not found');
});

async function startAuth() {
  const session = new StringSession('');
  const client = new TelegramClient(session, API_ID, API_HASH, { connectionRetries: 5 });

  await client.start({
    phoneNumber: '+18657192069',
    phoneCode: async () => {
      authState = 'waiting_code';
      console.log('[auth] Waiting for code via web UI...');
      return new Promise(r => { pendingResolve = r; });
    },
    password: async () => {
      authState = 'waiting_2fa';
      console.log('[auth] Waiting for 2FA password via web UI...');
      return new Promise(r => { pendingResolve = r; });
    },
    onError: (err) => console.error('Auth error:', err),
  });

  sessionString = client.session.save();
  authState = 'done';
  console.log('\n✅ Session string:', sessionString);
  await client.disconnect();
}

server.listen(PORT, () => {
  console.log(`Auth UI: http://localhost:${PORT}`);
  console.log('Open this URL on your phone/browser and enter the code there.');
  startAuth().catch(console.error);
});
