#!/usr/bin/env node
const fetch = require('node-fetch');

async function check() {
  const url = 'https://api-production-86f5.up.railway.app/ready';
  try {
    const res = await fetch(url);
    const data = await res.json();
    if (data.status !== 'ready' || data.checks.worker !== 'healthy') {
      console.error('JiraFlow degraded:', data);
      process.exit(1);
    }
    console.log('JiraFlow Backend: OK');
  } catch (err) {
    console.error('JiraFlow check failed:', err.message);
    process.exit(1);
  }
}

check();