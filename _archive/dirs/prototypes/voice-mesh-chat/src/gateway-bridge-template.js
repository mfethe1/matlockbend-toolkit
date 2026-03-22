import 'dotenv/config';
import { connect } from 'nats';

/**
 * Run one copy of this on each gateway host with AGENT_NAME set.
 * It subscribes to user voice turns and forwards them into local gateway ingress.
 *
 * Required env:
 *   AGENT_NAME=lenny|macklemore|rosie|winnie
 *   NATS_URL=nats://...
 *   GATEWAY_TURN_URL=http://127.0.0.1:8788/api/voice-turn
 */

const AGENT_NAME = process.env.AGENT_NAME;
const NATS_URL = process.env.NATS_URL || 'nats://127.0.0.1:4222';
const userSubject = process.env.NATS_SUBJECT_USER || 'voice.turn.user';
const agentPrefix = process.env.NATS_SUBJECT_AGENT_PREFIX || 'voice.turn.agent';
const GATEWAY_TURN_URL = process.env.GATEWAY_TURN_URL;

if (!AGENT_NAME || !GATEWAY_TURN_URL) {
  throw new Error('Missing AGENT_NAME or GATEWAY_TURN_URL');
}

(async () => {
  const nc = await connect({ servers: NATS_URL });
  console.log(`[gateway-bridge:${AGENT_NAME}] connected`);

  const sub = nc.subscribe(userSubject);
  for await (const msg of sub) {
    const turn = JSON.parse(new TextDecoder().decode(msg.data));

    const resp = await fetch(GATEWAY_TURN_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        conversation_id: turn.conversation_id,
        turn_id: turn.turn_id,
        text: turn.text,
        trace_id: turn.trace_id,
        sender: turn.sender,
      }),
    });

    if (!resp.ok) {
      console.error(`[gateway-bridge:${AGENT_NAME}] local gateway request failed`, resp.status);
      continue;
    }

    const data = await resp.json();
    if (!data?.text) continue;

    const event = {
      event_id: crypto.randomUUID(),
      trace_id: turn.trace_id,
      conversation_id: turn.conversation_id,
      turn_id: turn.turn_id,
      timestamp: new Date().toISOString(),
      sender: AGENT_NAME,
      modality: 'text',
      text: data.text,
      idempotency_key: `${turn.conversation_id}:${turn.turn_id}:${AGENT_NAME}`,
    };

    nc.publish(`${agentPrefix}.${AGENT_NAME}`, new TextEncoder().encode(JSON.stringify(event)));
  }
})();
