#!/usr/bin/env node
/**
 * OAuth Configuration Diagnostic Script
 * 
 * Run with: node scripts/check-oauth-config.js
 * 
 * Checks if OAuth providers are properly configured for SSO login.
 */

const path = require('path');
const fs = require('fs');

// Load .env.local manually since this runs outside Next.js
const envPath = path.join(__dirname, '..', '.env.local');

if (!fs.existsSync(envPath)) {
  console.error('\x1b[31m✗ .env.local file not found!\x1b[0m');
  console.log('  Create it by copying .env.local.example:');
  console.log('  cp .env.local.example .env.local');
  process.exit(1);
}

const envContent = fs.readFileSync(envPath, 'utf-8');
const env = {};

envContent.split('\n').forEach(line => {
  const trimmed = line.trim();
  if (trimmed && !trimmed.startsWith('#')) {
    const [key, ...valueParts] = trimmed.split('=');
    if (key) {
      env[key.trim()] = valueParts.join('=').trim();
    }
  }
});

console.log('\n\x1b[36m=== OAuth Configuration Check ===\x1b[0m\n');

// Check Google OAuth
console.log('\x1b[33mGoogle OAuth:\x1b[0m');
const googleClientId = env.GOOGLE_CLIENT_ID;
const googleClientSecret = env.GOOGLE_CLIENT_SECRET;
const googleEnabled = env.NEXT_PUBLIC_GOOGLE_ENABLED;

const hasGoogleId = googleClientId && !googleClientId.includes('your-');
const hasGoogleSecret = googleClientSecret && !googleClientSecret.includes('your-');
const isGoogleEnabled = googleEnabled === 'true';

console.log(`  GOOGLE_CLIENT_ID:          ${hasGoogleId ? '\x1b[32m✓ Set\x1b[0m' : '\x1b[31m✗ Missing or placeholder\x1b[0m'}`);
console.log(`  GOOGLE_CLIENT_SECRET:      ${hasGoogleSecret ? '\x1b[32m✓ Set\x1b[0m' : '\x1b[31m✗ Missing or placeholder\x1b[0m'}`);
console.log(`  NEXT_PUBLIC_GOOGLE_ENABLED: ${isGoogleEnabled ? '\x1b[32m✓ true\x1b[0m' : '\x1b[31m✗ Not enabled\x1b[0m'} (value: "${googleEnabled || 'undefined'}")`);

if (hasGoogleId && hasGoogleSecret && !isGoogleEnabled) {
  console.log('\x1b[33m  ⚠ Google credentials are set but NEXT_PUBLIC_GOOGLE_ENABLED is not "true"\x1b[0m');
}

// Check Microsoft OAuth
console.log('\n\x1b[33mMicrosoft OAuth:\x1b[0m');
const msClientId = env.MICROSOFT_CLIENT_ID;
const msClientSecret = env.MICROSOFT_CLIENT_SECRET;
const msEnabled = env.NEXT_PUBLIC_MICROSOFT_ENABLED;

const hasMsId = msClientId && !msClientId.includes('your-');
const hasMsSecret = msClientSecret && !msClientSecret.includes('your-');
const isMsEnabled = msEnabled === 'true';

console.log(`  MICROSOFT_CLIENT_ID:          ${hasMsId ? '\x1b[32m✓ Set\x1b[0m' : '\x1b[31m✗ Missing or placeholder\x1b[0m'}`);
console.log(`  MICROSOFT_CLIENT_SECRET:      ${hasMsSecret ? '\x1b[32m✓ Set\x1b[0m' : '\x1b[31m✗ Missing or placeholder\x1b[0m'}`);
console.log(`  NEXT_PUBLIC_MICROSOFT_ENABLED: ${isMsEnabled ? '\x1b[32m✓ true\x1b[0m' : '\x1b[31m✗ Not enabled\x1b[0m'} (value: "${msEnabled || 'undefined'}")`);

if (hasMsId && hasMsSecret && !isMsEnabled) {
  console.log('\x1b[33m  ⚠ Microsoft credentials are set but NEXT_PUBLIC_MICROSOFT_ENABLED is not "true"\x1b[0m');
}

// Check NextAuth URL
console.log('\n\x1b[33mNextAuth Configuration:\x1b[0m');
const nextAuthUrl = env.NEXTAUTH_URL;
console.log(`  NEXTAUTH_URL: ${nextAuthUrl ? `\x1b[32m${nextAuthUrl}\x1b[0m` : '\x1b[31m✗ Not set\x1b[0m'}`);

if (nextAuthUrl && nextAuthUrl.includes(':3000')) {
  console.log('\x1b[33m  ⚠ NEXTAUTH_URL uses port 3000, but dev server runs on 3002 by default\x1b[0m');
}

// Summary
console.log('\n\x1b[36m=== Summary ===\x1b[0m\n');

const googleReady = hasGoogleId && hasGoogleSecret;
const msReady = hasMsId && hasMsSecret;

if (!googleReady && !msReady) {
  console.log('\x1b[31m✗ No OAuth providers are fully configured.\x1b[0m');
  console.log('  SSO buttons will NOT appear on the login page.');
  console.log('\n  To fix:');
  console.log('  1. Get OAuth credentials from Google/Microsoft developer console');
  console.log('  2. Add them to frontend/.env.local');
  console.log('  3. Restart the dev server (npm run dev)');
} else {
  if (googleReady) {
    console.log(`\x1b[32m✓ Google OAuth: Configured\x1b[0m${isGoogleEnabled ? '' : ' \x1b[33m(but not enabled)\x1b[0m'}`);
  }
  if (msReady) {
    console.log(`\x1b[32m✓ Microsoft OAuth: Configured\x1b[0m${isMsEnabled ? '' : ' \x1b[33m(but not enabled)\x1b[0m'}`);
  }
  
  if ((googleReady && !isGoogleEnabled) || (msReady && !isMsEnabled)) {
    console.log('\n\x1b[33m⚠ Action needed:\x1b[0m');
    console.log('  Some providers have credentials but are not enabled.');
    console.log('  The NEXT_PUBLIC_*_ENABLED flags control whether buttons appear.');
    console.log('  Add these to .env.local:');
    if (googleReady && !isGoogleEnabled) {
      console.log('    NEXT_PUBLIC_GOOGLE_ENABLED=true');
    }
    if (msReady && !isMsEnabled) {
      console.log('    NEXT_PUBLIC_MICROSOFT_ENABLED=true');
    }
  }
}

console.log('\n\x1b[90mRemember: After changing .env.local, restart the dev server!\x1b[0m\n');
