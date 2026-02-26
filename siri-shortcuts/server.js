const http = require('http');
const { TelegramClient } = require('telegram');
const { StringSession } = require('telegram/sessions');

const API_ID = parseInt(process.env.API_ID || '39397348');
const API_HASH = process.env.API_HASH || '6bf02cc41a1a8f27e7479579e1b6dd00';
const SESSION_STRING = process.env.SESSION_STRING || '';
const AUTH_TOKEN = process.env.AUTH_TOKEN || 'siri-agent-relay-2026';
const GROUP_CHAT_ID = parseInt(process.env.CHAT_ID || '-5198788775');
const PORT = process.env.PORT || 3000;

const BOTS = {
  macklemore: { mention: '@MacklemoreFetheBot', id: 8551261669 },
  winnie: { mention: '@WinnieFetheBot', id: 8346521030 },
  rosie: { mention: '@RosieFetheBot', id: 8330733602 },
  lenny: { mention: '@LennyFetheBot', id: 8037988152 },
};

// Fuzzy voice matching — Siri might say "macro more" or "Mackle more"
const VOICE_ALIASES = {
  macklemore: 'macklemore', mack: 'macklemore', mac: 'macklemore',
  'mackle more': 'macklemore', 'macro more': 'macklemore',
  winnie: 'winnie', win: 'winnie', when: 'winnie', 'when he': 'winnie',
  rosie: 'rosie', rosy: 'rosie', rose: 'rosie',
  lenny: 'lenny', len: 'lenny', lennie: 'lenny', 'lany': 'lenny',
};

function resolveAgent(input) {
  const lower = (input || '').toLowerCase().trim();
  if (BOTS[lower]) return lower;
  if (VOICE_ALIASES[lower]) return VOICE_ALIASES[lower];
  // Fuzzy: check if input contains an agent name
  for (const name of Object.keys(BOTS)) {
    if (lower.includes(name)) return name;
  }
  for (const [alias, name] of Object.entries(VOICE_ALIASES)) {
    if (lower.includes(alias)) return name;
  }
  return null;
}

const AGENTS = Object.keys(BOTS);
let client = null;

async function getClient() {
  if (client && client.connected) return client;
  const session = new StringSession(SESSION_STRING);
  client = new TelegramClient(session, API_ID, API_HASH, { connectionRetries: 5 });
  await client.connect();
  console.log('[relay] Telegram client connected');
  return client;
}

async function pollForReply(chatId, botId, afterDate, timeoutMs = 90000) {
  const c = await getClient();
  const deadline = Date.now() + timeoutMs;
  const pollInterval = 2000;

  while (Date.now() < deadline) {
    await new Promise(r => setTimeout(r, pollInterval));
    try {
      const messages = await c.getMessages(chatId, { limit: 5 });
      for (const msg of messages) {
        const senderId = msg.senderId ? Number(msg.senderId) : null;
        if (senderId === botId && msg.date >= afterDate) {
          return msg.text || '(no text)';
        }
      }
    } catch (e) {
      console.error('[relay] poll error:', e.message);
    }
  }
  return null;
}

const server = http.createServer((req, res) => {
  if (req.method === 'GET') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    return res.end(JSON.stringify({ ok: true, agents: AGENTS, connected: !!(client && client.connected) }));
  }

  let body = '';
  req.on('data', c => (body += c));
  req.on('end', async () => {
    try {
      const data = JSON.parse(body);

      if (data.token !== AUTH_TOKEN) {
        res.writeHead(401, { 'Content-Type': 'application/json' });
        return res.end(JSON.stringify({ error: 'Unauthorized' }));
      }

      const agent = resolveAgent(data.agent);
      const text = data.text || data.message || '';
      const mode = data.mode || 'dm'; // 'dm' or 'group'

      if (!agent) {
        res.writeHead(400, { 'Content-Type': 'application/json' });
        return res.end(JSON.stringify({ error: `Couldn't recognize agent "${data.agent}". Say: ${AGENTS.join(', ')}` }));
      }
      if (!text) {
        res.writeHead(400, { 'Content-Type': 'application/json' });
        return res.end(JSON.stringify({ error: 'Missing text' }));
      }

      const bot = BOTS[agent];
      const timeoutMs = (data.timeout || 90) * 1000;
      const beforeSend = Math.floor(Date.now() / 1000);

      console.log(`[relay] agent=${agent} mode=${mode} text="${text.slice(0, 80)}"`);

      const c = await getClient();

      if (mode === 'group') {
        // Send to group, mentioning the bot
        await c.sendMessage(GROUP_CHAT_ID, { message: `${bot.mention} ${text}` });
        const reply = await pollForReply(GROUP_CHAT_ID, bot.id, beforeSend, timeoutMs);
        const cleaned = reply ? reply.replace(/^\*\*[^*]+\*\*\s*/, '') : null;
        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ ok: true, agent, reply: cleaned || 'Message sent. Check Telegram for response.' }));
      } else {
        // Send DM to the bot directly
        try {
          await c.sendMessage(bot.id, { message: text });
          const reply = await pollForReply(bot.id, bot.id, beforeSend, timeoutMs);
          const cleaned = reply ? reply.replace(/^\*\*[^*]+\*\*\s*/, '') : null;
          res.writeHead(200, { 'Content-Type': 'application/json' });
          res.end(JSON.stringify({ ok: true, agent, reply: cleaned || 'Message sent. Check Telegram for response.' }));
        } catch (dmErr) {
          // If DM fails (bot not started), fall back to group
          console.log(`[relay] DM failed for ${agent}, falling back to group:`, dmErr.message);
          await c.sendMessage(GROUP_CHAT_ID, { message: `${bot.mention} ${text}` });
          const reply = await pollForReply(GROUP_CHAT_ID, bot.id, beforeSend, timeoutMs);
          const cleaned = reply ? reply.replace(/^\*\*[^*]+\*\*\s*/, '') : null;
          res.writeHead(200, { 'Content-Type': 'application/json' });
          res.end(JSON.stringify({ ok: true, agent, reply: cleaned || 'Message sent via group. Check Telegram.', fallback: 'group' }));
        }
      }
    } catch (e) {
      console.error('[relay] error:', e.message);
      res.writeHead(500, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ error: e.message?.slice(0, 300) }));
    }
  });
});

async function main() {
  if (SESSION_STRING) await getClient();
  else console.log('[relay] No SESSION_STRING');
  server.listen(PORT, () => console.log(`Agent relay on :${PORT}`));
}

main().catch(console.error);
