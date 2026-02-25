import fs from 'node:fs';
import path from 'node:path';
import net from 'node:net';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '../..');
const DATA_DIR = path.join(ROOT, 'data');
const STATE_PATH = process.env.STATE_PATH || path.join(DATA_DIR, 'state.json');

const intervalMs = Number(process.env.PULSE_INTERVAL_MS || 15000);
const agents = (process.env.AGENTS || 'macklemore,rosie,winnie,lenny')
  .split(',')
  .map((x) => x.trim())
  .filter(Boolean);

const tasks = [
  { id: 'T-101', title: 'Presence API hardening', status: 'in_progress', owner_agent: 'macklemore' },
  { id: 'T-102', title: 'Dashboard overlays', status: 'in_progress', owner_agent: 'winnie' },
  { id: 'T-103', title: 'Task lease heartbeat', status: 'review', owner_agent: 'rosie' }
];

function ensure() {
  fs.mkdirSync(DATA_DIR, { recursive: true });
}

function jitter(n = 20) {
  return Math.floor(Math.random() * n);
}

function readCurrent() {
  try {
    return JSON.parse(fs.readFileSync(STATE_PATH, 'utf8'));
  } catch {
    return {};
  }
}

function parseHostPort(value, fallbackPort) {
  if (!value) return null;
  try {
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

function tcpProbe(host, port, timeoutMs = 1200) {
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
  const base = process.env.MEMU_BASE_URL || 'http://127.0.0.1:8000';
  const healthPath = process.env.MEMU_HEALTH_PATH || '/api/v1/memu/health';
  const key = process.env.MEMU_API_KEY || 'memu-dev-key';
  const url = `${base}${healthPath}`;
  try {
    const res = await fetch(url, { headers: { 'X-API-Key': key } });
    return {
      status: res.ok ? 'ok' : 'warn',
      endpoint: url,
      http_status: res.status,
      lag_seconds: null
    };
  } catch {
    return { status: 'down', endpoint: url, lag_seconds: null };
  }
}

async function probeTemporal() {
  const addr = process.env.TEMPORAL_ADDRESS || process.env.RAILWAY_TEMPORAL_ADDRESS || '127.0.0.1:7233';
  const hp = parseHostPort(addr, 7233);
  if (!hp) return { status: 'warn', address: addr, queue_depth: null };
  const ok = await tcpProbe(hp.host, hp.port);
  return {
    status: ok ? 'ok' : 'down',
    address: `${hp.host}:${hp.port}`,
    queue_depth: null
  };
}

async function probeNats() {
  const url = process.env.NATS_URL || process.env.NATS_LOCAL_URL || process.env.RAILWAY_NATS_URL || 'nats://127.0.0.1:4222';
  const hp = parseHostPort(url, 4222);
  if (!hp) return { status: 'warn', address: url, jetstream_lag: null };
  const ok = await tcpProbe(hp.host, hp.port);
  return {
    status: ok ? 'ok' : 'down',
    address: `${hp.host}:${hp.port}`,
    jetstream_lag: null
  };
}

async function writeState() {
  const nowIso = new Date().toISOString();
  const nowMin = Date.now();
  const current = readCurrent();

  const [memu, temporal, nats] = await Promise.all([probeMemU(), probeTemporal(), probeNats()]);

  const agentRows = agents.map((name, i) => ({
    gateway_id: 'gateway-main',
    agent_id: name,
    last_activity_ts: new Date(Date.now() - jitter(55) * 1000).toISOString(),
    session_count: 1 + (i % 3),
    build_version: 'v1',
    rotation_index: i + 1
  }));

  const payload = {
    ...current,
    generated_at: nowIso,
    agents: agentRows,
    tasks,
    events: [
      ...(current.events || []).slice(-200),
      { ts: nowIso, type: 'pulse.tick', message: 'heartbeat snapshot written' },
      { ts: nowIso, type: 'systems.probe', message: `memu=${memu.status} temporal=${temporal.status} nats=${nats.status}` },
      { ts: nowIso, type: 'rotation.order', message: 'macklemore -> rosie -> winnie -> lenny (skip offline)' }
    ].slice(-1000),
    systems: {
      memu,
      temporal,
      nats
    },
    metrics: {
      activeAgentsSeries: [
        { t: nowMin - 4 * 60000, v: 2 },
        { t: nowMin - 3 * 60000, v: 3 },
        { t: nowMin - 2 * 60000, v: 3 },
        { t: nowMin - 1 * 60000, v: 4 },
        { t: nowMin, v: 3 }
      ],
      tasksCompletedSeries: [
        { t: nowMin - 4 * 60000, v: 0 },
        { t: nowMin - 3 * 60000, v: 1 },
        { t: nowMin - 2 * 60000, v: 1 },
        { t: nowMin - 1 * 60000, v: 2 },
        { t: nowMin, v: 2 }
      ],
      messagesPerMinSeries: [
        { t: nowMin - 4 * 60000, v: 7 },
        { t: nowMin - 3 * 60000, v: 8 },
        { t: nowMin - 2 * 60000, v: 10 },
        { t: nowMin - 1 * 60000, v: 9 },
        { t: nowMin, v: 11 }
      ]
    },
    coord: current.coord || { messages: [] }
  };

  fs.writeFileSync(STATE_PATH, JSON.stringify(payload, null, 2));
  console.log(`[pulse-worker] wrote ${STATE_PATH} @ ${nowIso}`);
}

ensure();
await writeState();
setInterval(() => {
  writeState().catch((err) => {
    console.error('[pulse-worker] write failed', err?.message || err);
  });
}, intervalMs);
