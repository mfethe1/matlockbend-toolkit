import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import net from 'node:net';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '../../..');
const DATA_PATH = process.env.STATE_PATH || path.join(ROOT, 'data', 'state.json');
const DASHBOARD_PATH = path.join(ROOT, 'dashboard', 'index.html');
const port = Number(process.env.PORT || 8787);

const coordinationFeed = [];
const infraSnapshots = [];
const TOPICS = ['deploy', 'incident', 'research', 'handoff', 'general'];
const MEMU_BASE = process.env.MEMU_BASE_URL || 'http://127.0.0.1:8000/api/v1/memu';
const MEMU_KEY = process.env.MEMU_API_KEY || '';

// Format: "winnie-win:tok1,mack-mac:tok2,rosie-mac:tok3,lenny-linux:tok4"
const GATEWAY_TOKENS = Object.fromEntries(
  (process.env.GATEWAY_TOKENS || '')
    .split(',')
    .map((x) => x.trim())
    .filter(Boolean)
    .map((pair) => {
      const [id, token] = pair.split(':');
      return [id?.trim(), token?.trim()];
    })
    .filter(([id, token]) => id && token)
);

function defaultState() {
  return {
    generated_at: new Date().toISOString(),
    agents: [],
    tasks: [],
    events: [],
    metrics: { messagesPerMinSeries: [], tasksCompletedSeries: [], activeAgentsSeries: [] },
    by_gateway: {},
  };
}

function readState() {
  try {
    return { ...defaultState(), ...JSON.parse(fs.readFileSync(DATA_PATH, 'utf8')) };
  } catch {
    return defaultState();
  }
}

function writeState(next) {
  fs.mkdirSync(path.dirname(DATA_PATH), { recursive: true });
  fs.writeFileSync(DATA_PATH, JSON.stringify(next, null, 2));
}

const sendJson = (res, body, status = 200) => {
  res.writeHead(status, { 'content-type': 'application/json', 'cache-control': 'no-store' });
  res.end(JSON.stringify(body));
};

const sendHtml = (res, html, status = 200) => {
  res.writeHead(status, { 'content-type': 'text/html; charset=utf-8' });
  res.end(html);
};

async function parseBody(req) {
  const chunks = [];
  for await (const c of req) chunks.push(c);
  if (!chunks.length) return {};
  return JSON.parse(Buffer.concat(chunks).toString('utf8'));
}

function derivePresence(agents) {
  const now = Date.now();
  return agents.map((a) => {
    const last = new Date(a.last_activity_ts).getTime();
    const delta = Math.max(0, Math.floor((now - last) / 1000));
    let derived = 'offline';
    if (delta <= 60) derived = 'active';
    else if (delta <= 300) derived = 'idle';
    return { ...a, seconds_since_activity: delta, status: derived };
  });
}

function aggregateFromGateways(state) {
  const gateways = Object.values(state.by_gateway || {});
  const agents = gateways.map((g) => ({
    gateway_id: g.gateway_id,
    agent_id: g.agent_id,
    last_activity_ts: g.presence?.last_activity_ts || g.ts,
    session_count: g.presence?.session_count ?? 0,
    status: g.presence?.status || 'idle',
  }));
  const tasks = gateways.flatMap((g) => (Array.isArray(g.tasks) ? g.tasks : []));
  return { agents, tasks };
}

function parseHostPort(value, fallbackPort) {
  try {
    if (!value) return null;
    if (value.includes('://')) {
      const u = new URL(value);
      return { host: u.hostname, port: Number(u.port || fallbackPort) };
    }
    const [host, port] = value.split(':');
    return { host, port: Number(port || fallbackPort) };
  } catch {
    return null;
  }
}

function tcpProbe(host, port, timeoutMs = 1500) {
  return new Promise((resolve) => {
    const socket = new net.Socket();
    let done = false;
    const finish = (ok) => {
      if (done) return;
      done = true;
      socket.destroy();
      resolve(ok);
    };
    socket.setTimeout(timeoutMs);
    socket.once('connect', () => finish(true));
    socket.once('timeout', () => finish(false));
    socket.once('error', () => finish(false));
    socket.connect(port, host);
  });
}

async function probeMemU() {
  try {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 4000);
    const r = await fetch(`${MEMU_BASE}/health`, {
      headers: MEMU_KEY ? { 'X-API-Key': MEMU_KEY } : {},
      signal: ctrl.signal,
    });
    clearTimeout(timer);
    return { service: 'memU', status: r.ok ? 'healthy' : 'degraded', code: r.status, ts: new Date().toISOString() };
  } catch (e) {
    return { service: 'memU', status: 'down', error: String(e.message || e), ts: new Date().toISOString() };
  }
}

async function probeNats() {
  const natsUrl = process.env.NATS_URL || process.env.NATS_LOCAL_URL || process.env.RAILWAY_NATS_URL || 'nats://127.0.0.1:4222';
  const hp = parseHostPort(natsUrl, 4222);
  if (!hp) return { service: 'NATS', status: 'unknown', address: natsUrl, ts: new Date().toISOString() };
  const ok = await tcpProbe(hp.host, hp.port);
  return { service: 'NATS', status: ok ? 'healthy' : 'unreachable', address: `${hp.host}:${hp.port}`, ts: new Date().toISOString() };
}

async function probeTemporal() {
  const temporalAddr = process.env.TEMPORAL_ADDRESS || process.env.RAILWAY_TEMPORAL_ADDRESS || '127.0.0.1:7233';
  const hp = parseHostPort(temporalAddr, 7233);
  if (!hp) return { service: 'Temporal', status: 'unknown', address: temporalAddr, ts: new Date().toISOString() };
  const ok = await tcpProbe(hp.host, hp.port);
  return { service: 'Temporal', status: ok ? 'healthy' : 'unreachable', address: `${hp.host}:${hp.port}`, ts: new Date().toISOString() };
}

async function runInfraProbe() {
  const [memu, nats, temporal] = await Promise.all([probeMemU(), probeNats(), probeTemporal()]);
  const snap = { ts: new Date().toISOString(), services: [memu, nats, temporal] };
  infraSnapshots.unshift(snap);
  if (infraSnapshots.length > 120) infraSnapshots.length = 120;
  return snap;
}

runInfraProbe();
setInterval(runInfraProbe, 30_000);

function validateIngestPayload(body) {
  if (!body || typeof body !== 'object') return 'body_required';
  if (!body.gateway_id || !body.agent_id) return 'gateway_id_and_agent_id_required';
  if (!body.ts) return 'ts_required';
  if (!body.presence || typeof body.presence !== 'object') return 'presence_required';
  return null;
}

function authGateway(req, body) {
  if (!Object.keys(GATEWAY_TOKENS).length) return { ok: true }; // dev mode fallback
  const token = req.headers['x-gateway-token'];
  if (!token) return { ok: false, code: 401, error: 'missing_token' };
  const expected = GATEWAY_TOKENS[body.gateway_id];
  if (!expected) return { ok: false, code: 403, error: 'unknown_gateway' };
  if (token !== expected) return { ok: false, code: 403, error: 'invalid_token' };
  return { ok: true };
}

const server = http.createServer(async (req, res) => {
  try {
    const url = new URL(req.url, `http://${req.headers.host}`);
    const p = url.pathname;

    if (req.method === 'GET' && (p === '/' || p === '/dashboard')) {
      try {
        return sendHtml(res, fs.readFileSync(DASHBOARD_PATH, 'utf8'));
      } catch {
        return sendHtml(res, '<h1>Dashboard not found</h1>', 500);
      }
    }

    if (req.method === 'GET' && p === '/health') {
      return sendJson(res, { ok: true, service: 'presence-api', ts: new Date().toISOString() });
    }

    if (req.method === 'POST' && p === '/ingest/gateway-status') {
      const body = await parseBody(req);
      const invalid = validateIngestPayload(body);
      if (invalid) return sendJson(res, { error: invalid }, 400);

      const auth = authGateway(req, body);
      if (!auth.ok) return sendJson(res, { error: auth.error }, auth.code);

      const next = readState();
      next.by_gateway = next.by_gateway || {};
      next.by_gateway[body.gateway_id] = {
        gateway_id: body.gateway_id,
        agent_id: body.agent_id,
        ts: body.ts,
        presence: body.presence,
        tasks: Array.isArray(body.tasks) ? body.tasks : [],
        systems: body.systems || {},
        metrics: body.metrics || {},
      };

      const aggregate = aggregateFromGateways(next);
      next.agents = aggregate.agents;
      next.tasks = aggregate.tasks;
      next.generated_at = new Date().toISOString();
      next.events = [...(next.events || []), {
        ts: next.generated_at,
        type: 'ingest.gateway_status',
        message: `${body.gateway_id}/${body.agent_id}`,
      }].slice(-2000);

      writeState(next);
      return sendJson(res, { ok: true, received_at: next.generated_at, gateway_id: body.gateway_id });
    }

    if (req.method === 'GET' && p === '/presence') {
      const state = readState();
      const agents = derivePresence(state.agents || []);
      const summary = {
        active: agents.filter((a) => a.status === 'active').length,
        idle: agents.filter((a) => a.status === 'idle').length,
        offline: agents.filter((a) => a.status === 'offline').length,
      };
      return sendJson(res, { generated_at: new Date().toISOString(), summary, agents });
    }

    if (req.method === 'GET' && p === '/tasks') {
      const state = readState();
      return sendJson(res, { generated_at: new Date().toISOString(), tasks: state.tasks || [] });
    }

    if (req.method === 'GET' && p === '/metrics') {
      const state = readState();
      return sendJson(res, { generated_at: new Date().toISOString(), series: state.metrics || {} });
    }

    if (req.method === 'GET' && p === '/events') {
      const state = readState();
      return sendJson(res, { generated_at: new Date().toISOString(), events: state.events || [] });
    }

    if (req.method === 'POST' && p === '/coordination/send') {
      const body = await parseBody(req);
      const msg = {
        id: crypto.randomUUID(),
        ts: new Date().toISOString(),
        from: body.from || 'operator',
        to: body.to || 'broadcast',
        topic: TOPICS.includes(body.topic) ? body.topic : 'general',
        message: body.message || '',
        ack: false,
      };
      coordinationFeed.unshift(msg);
      if (coordinationFeed.length > 500) coordinationFeed.length = 500;
      return sendJson(res, { ok: true, msg_id: msg.id });
    }

    if (req.method === 'GET' && p === '/coordination/feed') {
      const topic = url.searchParams.get('topic');
      const agent = url.searchParams.get('agent');
      let feed = coordinationFeed;
      if (topic) feed = feed.filter((m) => m.topic === topic);
      if (agent) feed = feed.filter((m) => m.from === agent || m.to === agent || m.to === 'broadcast');
      return sendJson(res, { messages: feed.slice(0, 100), total: feed.length, topics: TOPICS });
    }

    if (req.method === 'GET' && p === '/coordination/topics') {
      return sendJson(res, { topics: TOPICS });
    }

    if (req.method === 'GET' && p === '/infra/health') {
      const latest = infraSnapshots[0] || await runInfraProbe();
      return sendJson(res, latest);
    }

    if (req.method === 'GET' && p === '/infra/history') {
      return sendJson(res, { snapshots: infraSnapshots.slice(0, 60) });
    }

    return sendJson(res, { error: 'not_found' }, 404);
  } catch (err) {
    return sendJson(res, { error: 'internal_error', detail: String(err.message || err) }, 500);
  }
});

server.listen(port, () => {
  console.log(`presence-api listening on :${port}`);
  console.log(`state: ${DATA_PATH}`);
  console.log(`gateway tokens configured: ${Object.keys(GATEWAY_TOKENS).length}`);
});
