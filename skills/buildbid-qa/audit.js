#!/usr/bin/env node

/**
 * BuildBid QA Audit Script
 * Runs a comprehensive check on the application health.
 */

const { execSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const REPO_DIR = path.join(process.env.HOME, '.openclaw/workspace/bidcraft');

console.log('🏗️ Starting BuildBid QA Audit...');

function runStep(name, cmd) {
  console.log(`\n--- [${name}] ---`);
  try {
    execSync(cmd, { stdio: 'inherit', cwd: REPO_DIR });
    console.log(`✅ ${name} Passed`);
    return true;
  } catch (err) {
    console.error(`❌ ${name} Failed`);
    return false;
  }
}

const results = {
  env: runStep('Environment Check', 'grep -E "NEXT_PUBLIC_SUPABASE_URL|NEXT_PUBLIC_SUPABASE_ANON_KEY|ANTHROPIC_API_KEY" .env.local'),
  build: runStep('Next.js Build', 'npm run build'),
  unitTests: runStep('Unit Tests', 'npm run test:unit'),
  e2eTests: runStep('E2E Tests (Playwright)', 'npm run test:e2e'),
};

console.log('\n--- QA Audit Summary ---');
Object.entries(results).forEach(([step, pass]) => {
  console.log(`${pass ? '✅' : '❌'} ${step}`);
});

if (Object.values(results).every(Boolean)) {
  console.log('\n🚀 ALL SYSTEMS GO. READY FOR LAUNCH.');
  process.exit(0);
} else {
  console.log('\n⚠️ SOME CHECKS FAILED. SEE LOGS ABOVE.');
  process.exit(1);
}
