#!/usr/bin/env node
/*
  Incremental Markdown -> memU sync
  - scans markdown files
  - ingests only changed files (mtime/size/hash)
  - chunk-level dedupe (skip unchanged chunks)
  - optional cleanup of stale chunks
*/

const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const https = require('https');

const DEFAULT_BASE = process.env.MEMU_BASE_URL || 'https://api-production-86f5.up.railway.app';
const API_KEY = process.env.MEMU_API_KEY || process.env.MEMU_SHARED_SECRET;

function parseArgs(argv) {
  const args = {
    root: process.cwd(),
    workspace: path.basename(process.cwd()),
    agent: process.env.MEMU_AGENT_ID || 'shared',
    stateFile: '.memu-sync-state.json',
    dryRun: false,
    cleanup: true,
    maxChunkChars: 1600,
    includeReports: true,
  };

  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--root') args.root = path.resolve(argv[++i]);
    else if (a === '--workspace') args.workspace = argv[++i];
    else if (a === '--agent') args.agent = argv[++i];
    else if (a === '--state-file') args.stateFile = argv[++i];
    else if (a === '--dry-run') args.dryRun = true;
    else if (a === '--no-cleanup') args.cleanup = false;
    else if (a === '--max-chars') args.maxChunkChars = Number(argv[++i] || 1600);
    else if (a === '--exclude-reports') args.includeReports = false;
  }

  args.stateFile = path.isAbsolute(args.stateFile)
    ? args.stateFile
    : path.join(args.root, args.stateFile);

  return args;
}

function sha256(s) {
  return crypto.createHash('sha256').update(s).digest('hex');
}

function readJSON(file, fallback) {
  try {
    return JSON.parse(fs.readFileSync(file, 'utf8'));
  } catch {
    return fallback;
  }
}

function writeJSON(file, obj) {
  fs.writeFileSync(file, JSON.stringify(obj, null, 2));
}

function walkMarkdown(root, includeReports) {
  const out = [];
  const skipDirs = new Set(['.git', 'node_modules', '.cache', '.next', 'dist', 'build']);

  function rec(dir) {
    const entries = fs.readdirSync(dir, { withFileTypes: true });
    for (const e of entries) {
      const abs = path.join(dir, e.name);
      if (e.isDirectory()) {
        if (skipDirs.has(e.name)) continue;
        if (!includeReports && e.name === 'reports') continue;
        rec(abs);
      } else if (e.isFile() && e.name.toLowerCase().endsWith('.md')) {
        out.push(abs);
      }
    }
  }

  rec(root);
  return out;
}

function inferNamespace(relPath, workspace) {
  const p = relPath.replace(/\\/g, '/').toLowerCase();
  if (p.includes('/memory/') || p.startsWith('memory/')) {
    const parts = p.split('/');
    const idx = parts.indexOf('memory');
    const maybeAgent = idx >= 0 ? parts[idx + 1] : null;
    if (maybeAgent && /^\w+$/.test(maybeAgent) && maybeAgent !== 'reports') {
      return `memory/${maybeAgent}`;
    }
    return `memory/${workspace}`;
  }
  if (p.includes('backlog') || p.endsWith('todo.md') || p.endsWith('tasks.md')) {
    return `backlog/${workspace}`;
  }
  return `docs/${workspace}`;
}

function splitMarkdown(md, maxChars) {
  const blocks = md
    .split(/\n(?=#+\s)/g)
    .map((s) => s.trim())
    .filter(Boolean);

  if (blocks.length === 0) return [];

  const chunks = [];
  let buf = '';

  for (const b of blocks) {
    if (!buf) {
      buf = b;
      continue;
    }

    if ((buf.length + 2 + b.length) <= maxChars) {
      buf += '\n\n' + b;
    } else {
      chunks.push(buf);
      if (b.length <= maxChars) {
        buf = b;
      } else {
        for (let i = 0; i < b.length; i += maxChars) {
          const part = b.slice(i, i + maxChars);
          if (part.length === maxChars) chunks.push(part);
          else buf = part;
        }
      }
    }
  }

  if (buf) chunks.push(buf);
  return chunks;
}

function memuRequest({ base, key, method, endpoint, body }) {
  const url = new URL(endpoint, base);
  return new Promise((resolve, reject) => {
    const req = https.request(
      {
        hostname: url.hostname,
        port: 443,
        method,
        path: url.pathname + url.search,
        headers: {
          'Content-Type': 'application/json',
          'X-MemU-Key': key,
          'X-API-Key': key,
        },
      },
      (res) => {
        let raw = '';
        res.on('data', (c) => raw += c);
        res.on('end', () => {
          let data = raw;
          try { data = raw ? JSON.parse(raw) : null; } catch {}
          if (res.statusCode >= 200 && res.statusCode < 300) {
            resolve(data);
          } else {
            reject(new Error(`memU ${method} ${endpoint} failed (${res.statusCode}): ${typeof data === 'string' ? data : JSON.stringify(data)}`));
          }
        });
      }
    );
    req.on('error', reject);
    if (body) req.write(JSON.stringify(body));
    req.end();
  });
}

async function detectMemuContract(base, key) {
  try {
    await memuRequest({
      base,
      key,
      method: 'GET',
      endpoint: '/api/v1/memu/memories?limit=1',
    });
    return { supportsLegacyMemories: true };
  } catch {
    return { supportsLegacyMemories: false };
  }
}

async function listNamespaceMemories(base, key, agent, namespace, supportsLegacyMemories) {
  if (!supportsLegacyMemories) return [];
  let offset = 0;
  const limit = 200;
  const all = [];
  while (true) {
    const q = `/api/v1/memu/memories?agent_id=${encodeURIComponent(agent)}&namespace=${encodeURIComponent(namespace)}&limit=${limit}&offset=${offset}`;
    const page = await memuRequest({ base, key, method: 'GET', endpoint: q });
    const rows = page.results || page.memories || [];
    all.push(...rows);
    if (rows.length < limit) break;
    offset += limit;
  }
  return all;
}

async function main() {
  const args = parseArgs(process.argv);

  if (!API_KEY && !args.dryRun) {
    throw new Error('Missing MEMU_API_KEY (or MEMU_SHARED_SECRET) in environment');
  }

  const state = readJSON(args.stateFile, {
    version: 1,
    updatedAt: null,
    files: {},
  });

  const contract = args.dryRun
    ? { supportsLegacyMemories: false }
    : await detectMemuContract(DEFAULT_BASE, API_KEY);

  const allMd = walkMarkdown(args.root, args.includeReports);
  let changed = 0;
  let chunkWrites = 0;
  let chunkSkips = 0;
  let chunkDeletes = 0;

  for (const abs of allMd) {
    const rel = path.relative(args.root, abs).replace(/\\/g, '/');
    const stat = fs.statSync(abs);
    const text = fs.readFileSync(abs, 'utf8');
    const fileHash = sha256(text);

    const prev = state.files[rel];
    const sameFile = prev && prev.fileHash === fileHash && prev.size === stat.size;
    if (sameFile) continue;

    changed += 1;
    const namespace = inferNamespace(rel, args.workspace);
    const chunks = splitMarkdown(text, args.maxChunkChars);
    const nowIso = new Date(stat.mtimeMs).toISOString();

    const prevChunksByKey = new Map((prev?.chunks || []).map((c) => [c.key, c.hash]));
    const currentChunkMap = [];

    for (let i = 0; i < chunks.length; i++) {
      const rawChunk = chunks[i];
      const chash = sha256(rawChunk);
      const key = `mdsync:v1:${args.workspace}:${rel}:chunk:${i}`;
      currentChunkMap.push({ key, hash: chash });

      if (prevChunksByKey.get(key) === chash) {
        chunkSkips += 1;
        continue;
      }

      const content = [
        `SOURCE_PATH: ${rel}`,
        `WORKSPACE: ${args.workspace}`,
        `CHUNK_INDEX: ${i}`,
        `CHUNK_HASH: ${chash}`,
        `UPDATED_AT: ${nowIso}`,
        '---',
        rawChunk,
      ].join('\n');

      if (!args.dryRun) {
        if (contract.supportsLegacyMemories) {
          await memuRequest({
            base: DEFAULT_BASE,
            key: API_KEY,
            method: 'PUT',
            endpoint: '/api/v1/memu/memories',
            body: {
              agent_id: args.agent,
              namespace,
              key,
              content,
            },
          });
        } else {
          await memuRequest({
            base: DEFAULT_BASE,
            key: API_KEY,
            method: 'POST',
            endpoint: '/api/v1/memu/upsert',
            body: {
              content,
              metadata: {
                agent: args.agent,
                namespace,
                key,
                source: 'md_to_memu_sync',
              },
            },
          });
        }
      }
      chunkWrites += 1;
    }

    if (args.cleanup && contract.supportsLegacyMemories && prev?.chunks?.length) {
      const currentKeys = new Set(currentChunkMap.map((c) => c.key));
      const staleKeys = prev.chunks.filter((c) => !currentKeys.has(c.key)).map((c) => c.key);
      if (staleKeys.length > 0 && !args.dryRun) {
        const rows = await listNamespaceMemories(DEFAULT_BASE, API_KEY, args.agent, namespace, contract.supportsLegacyMemories);
        const byKey = new Map();
        for (const r of rows) byKey.set(r.key, r.id);
        for (const sk of staleKeys) {
          const id = byKey.get(sk);
          if (!id) continue;
          await memuRequest({
            base: DEFAULT_BASE,
            key: API_KEY,
            method: 'DELETE',
            endpoint: `/api/v1/memu/memories/${id}`,
          });
          chunkDeletes += 1;
        }
      }
    }

    state.files[rel] = {
      fileHash,
      size: stat.size,
      mtimeMs: stat.mtimeMs,
      namespace,
      chunks: currentChunkMap,
      syncedAt: new Date().toISOString(),
    };
  }

  state.updatedAt = new Date().toISOString();
  if (!args.dryRun) writeJSON(args.stateFile, state);

  console.log(JSON.stringify({
    ok: true,
    root: args.root,
    totalMarkdownFiles: allMd.length,
    changedFiles: changed,
    chunkWrites,
    chunkSkips,
    chunkDeletes,
    dryRun: args.dryRun,
    stateFile: args.stateFile,
    agent: args.agent,
    workspace: args.workspace,
    contract,
  }, null, 2));
}

main().catch((err) => {
  console.error(err.message || err);
  process.exit(1);
});
