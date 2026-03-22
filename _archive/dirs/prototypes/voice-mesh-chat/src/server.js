import 'dotenv/config';
import express from 'express';
import multer from 'multer';
import { connect } from 'nats';
import { randomUUID } from 'node:crypto';
import { WebSocketServer } from 'ws';
import fs from 'node:fs/promises';

const app = express();
const upload = multer({ dest: '/tmp' });

app.use(express.json({ limit: '2mb' }));
app.use(express.static(new URL('../public', import.meta.url).pathname));

const PORT = Number(process.env.PORT || 8787);
const NATS_URL = process.env.NATS_URL || 'nats://127.0.0.1:4222';
const NATS_SUBJECT_USER = process.env.NATS_SUBJECT_USER || 'voice.turn.user';
const NATS_SUBJECT_AGENT_PREFIX = process.env.NATS_SUBJECT_AGENT_PREFIX || 'voice.turn.agent';

let nc = null;
let natsReady = false;
const wsClients = new Set();

function nowIso() {
  return new Date().toISOString();
}

function toEvent(partial) {
  return {
    event_id: randomUUID(),
    trace_id: randomUUID(),
    timestamp: nowIso(),
    ...partial,
    idempotency_key:
      partial.idempotency_key ||
      `${partial.conversation_id}:${partial.turn_id}:${partial.sender}`,
  };
}

async function publishNats(subject, event) {
  if (!natsReady || !nc) return false;
  nc.publish(subject, new TextEncoder().encode(JSON.stringify(event)));
  return true;
}

async function writeMemu(event) {
  const url = process.env.MEMU_WRITE_URL;
  if (!url) return { ok: false, skipped: true };

  try {
    const res = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(process.env.MEMU_API_KEY
          ? { 'X-API-Key': process.env.MEMU_API_KEY }
          : {}),
      },
      body: JSON.stringify(event),
    });
    return { ok: res.ok, status: res.status };
  } catch (err) {
    return { ok: false, error: String(err?.message || err) };
  }
}

function broadcast(json) {
  const payload = JSON.stringify(json);
  for (const client of wsClients) {
    if (client.readyState === 1) client.send(payload);
  }
}

async function runWhisperEndpoint(tempPath) {
  const endpoint = process.env.WHISPER_ENDPOINT;
  if (!endpoint) throw new Error('WHISPER_ENDPOINT not configured');

  const form = new FormData();
  const fileBuffer = await fs.readFile(tempPath);
  const file = new File([fileBuffer], 'audio.webm', { type: 'audio/webm' });
  form.append('file', file);
  form.append('model', process.env.WHISPER_MODEL || 'Systran/faster-whisper-large-v3');

  const res = await fetch(endpoint, {
    method: 'POST',
    headers: process.env.WHISPER_API_KEY
      ? { Authorization: `Bearer ${process.env.WHISPER_API_KEY}` }
      : {},
    body: form,
  });

  if (!res.ok) {
    const body = await res.text();
    throw new Error(`Whisper endpoint failed: ${res.status} ${body}`);
  }
  const data = await res.json();
  return data.text || data.transcript || '';
}

async function cleanupTranscriptGemini(rawText) {
  if (!rawText?.trim()) return rawText;
  if (!process.env.GEMINI_API_KEY) return rawText;

  const model = process.env.GEMINI_MODEL || 'gemini-3.1-flash';
  const url = `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${process.env.GEMINI_API_KEY}`;
  const prompt = `Clean this speech transcript for readability while preserving intent. Fix obvious misrecognitions, punctuation, and capitalization. Return only corrected text.\n\nTranscript:\n${rawText}`;

  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      contents: [{ role: 'user', parts: [{ text: prompt }] }],
      generationConfig: { temperature: 0.1 },
    }),
  });

  if (!res.ok) return rawText;
  const data = await res.json();
  return (
    data?.candidates?.[0]?.content?.parts?.map((p) => p.text).join('')?.trim() ||
    rawText
  );
}

app.get('/health', (_req, res) => {
  res.json({ ok: true, natsReady, stt_mode: process.env.STT_MODE || 'browser' });
});

app.post('/api/turn', async (req, res) => {
  const { text, conversation_id = 'default', agent_mode = 'panel' } = req.body || {};
  if (!text?.trim()) return res.status(400).json({ error: 'text required' });

  const turn_id = randomUUID();
  const event = toEvent({
    conversation_id,
    turn_id,
    sender: 'user',
    modality: 'text',
    text,
    agent_mode,
  });

  await publishNats(NATS_SUBJECT_USER, event);
  await writeMemu({ ...event, type: 'user_turn' });
  broadcast({ type: 'user_turn', event });

  res.json({ ok: true, event });
});

app.post('/api/transcribe', upload.single('audio'), async (req, res) => {
  const sttMode = process.env.STT_MODE || 'browser';

  if (!req.file) return res.status(400).json({ error: 'audio file required' });

  try {
    if (sttMode !== 'whisper-endpoint') {
      return res.status(400).json({
        error: `STT_MODE=${sttMode} does not support backend transcription; use browser mode or set STT_MODE=whisper-endpoint`,
      });
    }

    const raw = await runWhisperEndpoint(req.file.path);
    const corrected = await cleanupTranscriptGemini(raw);
    res.json({ ok: true, transcript: corrected, raw });
  } catch (err) {
    res.status(500).json({ error: String(err?.message || err) });
  } finally {
    await fs.unlink(req.file.path).catch(() => {});
  }
});

async function start() {
  try {
    nc = await connect({ servers: NATS_URL, timeout: 2_000 });
    natsReady = true;
    console.log(`[voice-mesh] NATS connected: ${NATS_URL}`);

    const sub = nc.subscribe(`${NATS_SUBJECT_AGENT_PREFIX}.*`);
    (async () => {
      for await (const msg of sub) {
        try {
          const data = JSON.parse(new TextDecoder().decode(msg.data));
          broadcast({ type: 'agent_turn', subject: msg.subject, event: data });
          await writeMemu({ ...data, type: 'agent_turn', nats_subject: msg.subject });
        } catch (err) {
          console.error('Failed to process agent message', err);
        }
      }
    })();
  } catch (err) {
    natsReady = false;
    console.warn(`[voice-mesh] NATS not connected (${NATS_URL}): ${err?.message || err}`);
  }

  const server = app.listen(PORT, () => {
    console.log(`[voice-mesh] listening on http://localhost:${PORT}`);
  });

  const wss = new WebSocketServer({ server, path: '/ws' });
  wss.on('connection', (ws) => {
    wsClients.add(ws);
    ws.send(JSON.stringify({ type: 'system', text: 'connected' }));
    ws.on('close', () => wsClients.delete(ws));
  });
}

start();
