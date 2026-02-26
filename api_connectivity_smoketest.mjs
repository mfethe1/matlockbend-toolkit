// api_connectivity_smoketest.mjs
// Smoke-test connectivity for key trading APIs using the canonical .env from Edrive.
// SECURITY: never prints secrets; only prints status + minimal sample fields.

import fs from 'node:fs';
import path from 'node:path';

function loadEnvFile(envPath) {
  const text = fs.readFileSync(envPath, 'utf8');
  for (const rawLine of text.split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line || line.startsWith('#')) continue;
    const idx = line.indexOf('=');
    if (idx <= 0) continue;
    const k = line.slice(0, idx).trim();
    let v = line.slice(idx + 1).trim();
    // strip optional quotes
    if ((v.startsWith('"') && v.endsWith('"')) || (v.startsWith("'") && v.endsWith("'"))) {
      v = v.slice(1, -1);
    }
    if (!process.env[k]) process.env[k] = v;
  }
}

async function jget(url, opts = {}) {
  const res = await fetch(url, { ...opts, headers: { ...(opts.headers || {}) } });
  const text = await res.text();
  let json;
  try { json = JSON.parse(text); } catch { json = null; }
  return { ok: res.ok, status: res.status, json, text: text.slice(0, 300) };
}

function redact(obj, maxStr = 120) {
  if (obj == null) return obj;
  if (typeof obj === 'string') return obj.slice(0, maxStr);
  if (Array.isArray(obj)) return obj.slice(0, 3).map(x => redact(x, maxStr));
  if (typeof obj === 'object') {
    const out = {};
    for (const [k, v] of Object.entries(obj)) {
      // drop any key-like fields
      if (/key|token|secret|authorization/i.test(k)) continue;
      out[k] = redact(v, maxStr);
      if (Object.keys(out).length >= 12) break;
    }
    return out;
  }
  return obj;
}

async function run() {
  const envPath = '/Volumes/Edrive/Projects/Options_probability/.env';
  if (!fs.existsSync(envPath)) {
    console.error('ERROR: .env not found at', envPath);
    process.exit(2);
  }
  loadEnvFile(envPath);

  const results = [];
  const push = (name, r, sample) => results.push({ name, ok: r.ok, status: r.status, sample: redact(sample) });

  // Polygon (stocks quote snapshot)
  if (process.env.POLYGON_API_KEY) {
    const r = await jget(`https://api.polygon.io/v2/aggs/ticker/SPY/prev?adjusted=true&apiKey=${encodeURIComponent(process.env.POLYGON_API_KEY)}`);
    push('polygon:v2/aggs/ticker/SPY/prev', r, r.json?.results?.[0] ?? r.json);
  }

  // Finnhub (quote)
  if (process.env.FINNHUB_API_KEY) {
    const r = await jget(`https://finnhub.io/api/v1/quote?symbol=SPY&token=${encodeURIComponent(process.env.FINNHUB_API_KEY)}`);
    push('finnhub:quote SPY', r, r.json);
  }

  // TwelveData (quote)
  if (process.env.TWELVEDATA_API_KEY) {
    const r = await jget(`https://api.twelvedata.com/quote?symbol=SPY&apikey=${encodeURIComponent(process.env.TWELVEDATA_API_KEY)}`);
    push('twelvedata:quote SPY', r, r.json);
  }

  // FMP (quote) — NOTE: /api/v3 endpoints are now "legacy" and return 403 for non-legacy accounts.
  // Current working base is /stable/*
  if (process.env.FMP_API_KEY) {
    const r = await jget(`https://financialmodelingprep.com/stable/quote-short?symbol=SPY&apikey=${encodeURIComponent(process.env.FMP_API_KEY)}`);
    push('fmp:stable/quote-short SPY', r, Array.isArray(r.json) ? r.json[0] : r.json);
  }

  // Alpha Vantage (GLOBAL_QUOTE)
  if (process.env.ALPHA_VANTAGE_API_KEY) {
    const r = await jget(`https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol=SPY&apikey=${encodeURIComponent(process.env.ALPHA_VANTAGE_API_KEY)}`);
    push('alphavantage:GLOBAL_QUOTE SPY', r, r.json?.['Global Quote'] ?? r.json);
  }

  // FRED (series observation) - requires api_key
  if (process.env.FRED_API_KEY) {
    const r = await jget(`https://api.stlouisfed.org/fred/series/observations?series_id=FEDFUNDS&api_key=${encodeURIComponent(process.env.FRED_API_KEY)}&file_type=json&limit=1&sort_order=desc`);
    push('fred:series/observations FEDFUNDS', r, r.json?.observations?.[0] ?? r.json);
  }

  // Massive API (options snapshot) - uses query param per our notes
  if (process.env.MASSIVE_API_KEY) {
    const r = await jget(`https://api.massive.com/v3/snapshot/options/SPY?apiKey=${encodeURIComponent(process.env.MASSIVE_API_KEY)}`);
    push('massive:v3/snapshot/options/SPY', r, r.json?.results?.[0] ?? r.json);
  }

  // Unusual Whales (simple endpoint: market tide) - guessing header name; we try both.
  if (process.env.UNUSUALWHALES_API_KEY) {
    let r = await jget('https://api.unusualwhales.com/api/market/tide', {
      headers: { Authorization: `Bearer ${process.env.UNUSUALWHALES_API_KEY}` }
    });
    if (!r.ok) {
      r = await jget('https://api.unusualwhales.com/api/market/tide', {
        headers: { 'x-api-key': process.env.UNUSUALWHALES_API_KEY }
      });
    }
    push('unusualwhales:market/tide', r, r.json);
  }

  // ORATS - verify token works with a low-cost endpoint (summaries)
  if (process.env.ORATS_API_KEY) {
    const r = await jget(`https://api.orats.io/datav2/summaries?token=${encodeURIComponent(process.env.ORATS_API_KEY)}&ticker=SPY`);
    push('orats:datav2/summaries SPY', r, Array.isArray(r.json?.data) ? r.json.data[0] : r.json);
  }

  console.log(JSON.stringify({
    timestamp: new Date().toISOString(),
    host: process.env.HOSTNAME,
    results
  }, null, 2));
}

run().catch(e => {
  console.error('FATAL', e);
  process.exit(1);
});
