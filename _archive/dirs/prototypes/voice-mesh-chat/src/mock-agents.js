import 'dotenv/config';
import { connect } from 'nats';
import { randomUUID } from 'node:crypto';

const NATS_URL = process.env.NATS_URL || 'nats://127.0.0.1:4222';
const userSubject = process.env.NATS_SUBJECT_USER || 'voice.turn.user';
const agentPrefix = process.env.NATS_SUBJECT_AGENT_PREFIX || 'voice.turn.agent';

const agents = [
  { name: 'lenny', style: 'QA-focused: ' },
  { name: 'macklemore', style: 'Infra-focused: ' },
  { name: 'rosie', style: 'Analyst-focused: ' },
  { name: 'winnie', style: 'Product-focused: ' },
];

function replyText(agent, text) {
  return `${agent.style}${text}`;
}

(async () => {
  const nc = await connect({ servers: NATS_URL });
  console.log(`[mock-agents] connected to ${NATS_URL}`);

  const sub = nc.subscribe(userSubject);
  for await (const msg of sub) {
    const data = JSON.parse(new TextDecoder().decode(msg.data));

    for (const agent of agents) {
      const event = {
        event_id: randomUUID(),
        trace_id: data.trace_id || randomUUID(),
        conversation_id: data.conversation_id,
        turn_id: data.turn_id,
        timestamp: new Date().toISOString(),
        sender: agent.name,
        modality: 'text',
        text: replyText(agent, data.text),
        idempotency_key: `${data.conversation_id}:${data.turn_id}:${agent.name}`,
      };

      nc.publish(`${agentPrefix}.${agent.name}`, new TextEncoder().encode(JSON.stringify(event)));
    }
  }
})();
