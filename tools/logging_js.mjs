import fs from 'node:fs';
import path from 'node:path';

const ROOT = '/Users/mfethe/openclaw-shared/workspace';
const LOG_DIR = path.join(ROOT, 'data', 'logs');

function redact(text) {
  return String(text)
    .replace(/sk-[A-Za-z0-9]{20,}/g, '[REDACTED_SECRET]')
    .replace(/AKIA[0-9A-Z]{16}/g, '[REDACTED_SECRET]')
    .replace(/Bearer\s+[A-Za-z0-9\-._~+/]+=*/gi, '[REDACTED_SECRET]')
    .replace(/(password|api[_-]?key|token)\s*[:=]\s*\S+/gi, '[REDACTED_SECRET]');
}

export function logEvent(event, level='info', message='', payload={}) {
  fs.mkdirSync(LOG_DIR, { recursive: true });
  const rec = {
    timestamp: new Date().toISOString(),
    event,
    level,
    message: redact(message),
    payload: JSON.parse(redact(JSON.stringify(payload || {}))),
  };
  const line = JSON.stringify(rec) + '\n';
  fs.appendFileSync(path.join(LOG_DIR, `${event}.jsonl`), line);
  fs.appendFileSync(path.join(LOG_DIR, 'all.jsonl'), line);
  return rec;
}
