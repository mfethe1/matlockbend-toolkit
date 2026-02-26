#!/usr/bin/env node
import os from 'node:os';

const HUB_URL = process.env.HUB_URL || 'https://desktop-pbe7j2v.tailf243d5.ts.net';
const INGEST_PATH = process.env.INGEST_PATH || '/ingest/gateway-status';
const GATEWAY_ID = process.env.GATEWAY_ID || 'mack-mac';
const AGENT_ID = process.env.AGENT_ID || 'macklemore';
const GATEWAY_TOKEN = process.env.GATEWAY_TOKEN || '';

const MEMU_STATUS = process.env.MEMU_STATUS || 'unknown';
const NATS_STATUS = process.env.NATS_STATUS || 'unknown';
const TEMPORAL_STATUS = process.env.TEMPORAL_STATUS || 'unknown';

if (!GATEWAY_TOKEN) {
  console.error('Missing GATEWAY_TOKEN');
  process.exit(1);
}

const payload = {
  gateway_id: GATEWAY_ID,
  agent_id: AGENT_ID,
  ts: new Date().toISOString(),
  presence: {
    status: 'active',
    last_activity_ts: new Date().toISOString(),
    session_count: 1,
    hostname: os.hostname()
  },
  systems: {
    memu: { status: MEMU_STATUS },
    nats: { status: NATS_STATUS },
    temporal: { status: TEMPORAL_STATUS }
  },
  tasks: [],
  metrics: {
    messages_per_min: 0,
    tasks_completed_1h: 0
  }
};

const res = await fetch(`${HUB_URL}${INGEST_PATH}`, {
  method: 'POST',
  headers: {
    'content-type': 'application/json',
    'x-gateway-token': GATEWAY_TOKEN
  },
  body: JSON.stringify(payload)
});

const text = await res.text();
console.log(`status=${res.status} body=${text}`);
if (!res.ok) process.exit(2);
