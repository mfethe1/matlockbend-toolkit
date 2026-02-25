import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '../../..');
const DATA_PATH = process.env.STATE_PATH || path.join(ROOT, 'data', 'state.json');
const DASHBOARD_PATH = path.join(ROOT, 'dashboard', 'index.html');
const port = Number(process.env.PORT || 8787);
const BUILD_SHA = process.env.BUILD_SHA || 'dev';

function defaultState() {
  return {
    generated_at: new Date().toISOString(),
    agents: [],
    tasks: [],
    events: [],
    coord: { messages: [] },
    systems: {
      memu: { status: 'unknown', lag_seconds: null },
      temporal: { status: 'unknown', queue_depth: null },
      nats: { status: 'unknown', jetstream_lag: null }
    },
    metrics: {
      activeAgentsSeries: [],
      tasksCompletedSeries: [],
      messagesPerMinSeries: []
    }
  };
}

function readState() {
  try {
    const raw = fs.readFileSync(DATA_PATH, 'utf8');
    return { ...defaultState(), ...JSON.parse(raw) };
  } catch {
    return defaultState();
  }
}

function writeState(next) {
  const dir = path.dirname(DATA_PATH);
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(DATA_PATH, JSON.stringify(next, null, 2));
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    req.on('data', (c) => chunks.push(c));
    req.on('end', () => {
      try {
        const raw = Buffer.concat(chunks).toString('utf8') || '{}';
        resolve(JSON.parse(raw));
      } catch (e) {
        reject(e);
      }
    });
    req.on('error', reject);
  });
}

const sendJson = (res, body, status = 200) => {
  res.writeHead(status, {
    'content-type': 'application/json',
    'cache-control': 'no-store'
  });
  res.end(JSON.stringify(body));
};

const sendHtml = (res, html, status = 200) => {
  res.writeHead(status, { 'content-type': 'text/html; charset=utf-8' });
  res.end(html);
};

function derivePresence(agents) {
  const now = Date.now();
  return agents.map((a) => {
    const last = new Date(a.last_activity_ts).getTime();
    const delta = Number.isFinite(last) ? Math.max(0, Math.floor((now - last) / 1000)) : 999999;
    let derived = 'offline';
    if (delta <= 60) derived = 'active';
    else if (delta <= 300) derived = 'idle';
    return { ...a, seconds_since_activity: delta, status: derived };
  });
}

const server = http.createServer(async (req, res) => {
  const state = readState();
  const url = new URL(req.url, `http://${req.headers.host || 'localhost'}`);

  if (url.pathname === '/' || url.pathname === '/dashboard') {
    try {
      return sendHtml(res, fs.readFileSync(DASHBOARD_PATH, 'utf8'));
    } catch {
      return sendHtml(res, '<h1>Dashboard missing</h1>', 500);
    }
  }

  if (url.pathname === '/health') {
    return sendJson(res, { ok: true, service: 'presence-api', build_sha: BUILD_SHA, generated_at: new Date().toISOString() });
  }

  if (url.pathname === '/build') {
    return sendJson(res, { build_sha: BUILD_SHA, generated_at: new Date().toISOString() });
  }

  if (url.pathname === '/presence') {
    const agents = derivePresence(state.agents || []);
    const summary = {
      active: agents.filter((a) => a.status === 'active').length,
      idle: agents.filter((a) => a.status === 'idle').length,
      offline: agents.filter((a) => a.status === 'offline').length
    };
    return sendJson(res, { generated_at: new Date().toISOString(), summary, agents });
  }

  if (url.pathname === '/tasks') {
    return sendJson(res, { generated_at: new Date().toISOString(), tasks: state.tasks || [] });
  }

  if (url.pathname === '/metrics') {
    return sendJson(res, { generated_at: new Date().toISOString(), series: state.metrics || {} });
  }

  if (url.pathname === '/events') {
    return sendJson(res, { generated_at: new Date().toISOString(), events: state.events || [] });
  }

  if (url.pathname === '/systems') {
    return sendJson(res, { generated_at: new Date().toISOString(), systems: state.systems || {} });
  }

  if (url.pathname === '/coord/topics') {
    const msgs = state.coord?.messages || [];
    const byTopic = msgs.reduce((acc, m) => {
      acc[m.topic] = (acc[m.topic] || 0) + 1;
      return acc;
    }, {});
    return sendJson(res, { generated_at: new Date().toISOString(), topics: byTopic });
  }

  if (url.pathname === '/coord/messages') {
    const topic = url.searchParams.get('topic');
    const msgs = (state.coord?.messages || []).filter((m) => !topic || m.topic === topic);
    return sendJson(res, { generated_at: new Date().toISOString(), messages: msgs.slice(-200) });
  }

  if (url.pathname === '/coord/message' && req.method === 'POST') {
    try {
      const body = await readBody(req);
      const text = String(body.text || '').trim();
      const topic = String(body.topic || 'general').trim();
      const from = String(body.from || 'operator').trim();
      if (!text) return sendJson(res, { error: 'text_required' }, 400);

      const msg = {
        id: `m_${Date.now()}`,
        ts: new Date().toISOString(),
        topic,
        from,
        text,
        targets: Array.isArray(body.targets) ? body.targets : ['all']
      };

      const next = readState();
      next.coord = next.coord || { messages: [] };
      next.coord.messages = [...(next.coord.messages || []), msg].slice(-1000);
      next.events = [...(next.events || []), { ts: msg.ts, type: 'coord.message', message: `${from} -> ${topic}` }].slice(-1000);
      next.generated_at = msg.ts;
      writeState(next);
      return sendJson(res, { ok: true, message: msg });
    } catch {
      return sendJson(res, { error: 'invalid_json' }, 400);
    }
  }

  return sendJson(res, { error: 'not_found' }, 404);
});

server.listen(port, () => {
  console.log(`presence-api listening on :${port}`);
  console.log(`state: ${DATA_PATH}`);
});
