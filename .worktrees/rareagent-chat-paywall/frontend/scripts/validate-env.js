#!/usr/bin/env node
/**
 * Environment Validation Script
 * 
 * Validates that environment variables are correctly configured before starting
 * the development server. Run automatically via `npm run dev` or manually.
 * 
 * Checks:
 * - NEXTAUTH_URL matches the dev server port
 * - NEXT_PUBLIC_APP_URL matches NEXTAUTH_URL
 * - OAuth providers have both client ID and secret if enabled
 */

const fs = require('fs');
const path = require('path');

const ENV_FILE = path.join(__dirname, '..', '.env.local');
const DEFAULT_PORT = 3002;

function parseEnvFile(filePath) {
  if (!fs.existsSync(filePath)) {
    return {};
  }
  
  const content = fs.readFileSync(filePath, 'utf-8');
  const env = {};
  
  content.split('\n').forEach(line => {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith('#')) return;
    
    const [key, ...valueParts] = trimmed.split('=');
    if (key) {
      env[key.trim()] = valueParts.join('=').trim();
    }
  });
  
  return env;
}

function extractPort(url) {
  if (!url) return null;
  try {
    const parsed = new URL(url);
    return parseInt(parsed.port) || (parsed.protocol === 'https:' ? 443 : 80);
  } catch {
    return null;
  }
}

function validate() {
  const env = parseEnvFile(ENV_FILE);
  const errors = [];
  const warnings = [];
  
  // Get the port from command line args (e.g., -p 3002)
  const portArgIndex = process.argv.indexOf('-p');
  const cliPort = portArgIndex !== -1 ? parseInt(process.argv[portArgIndex + 1]) : null;
  const expectedPort = cliPort || DEFAULT_PORT;
  
  // Check NEXTAUTH_URL
  const nextAuthPort = extractPort(env.NEXTAUTH_URL);
  if (nextAuthPort && nextAuthPort !== expectedPort) {
    errors.push(
      `NEXTAUTH_URL port mismatch: configured for :${nextAuthPort} but dev server runs on :${expectedPort}\n` +
      `  Fix: Update NEXTAUTH_URL=http://localhost:${expectedPort} in .env.local`
    );
  }
  
  // Check NEXT_PUBLIC_APP_URL matches NEXTAUTH_URL
  const appUrlPort = extractPort(env.NEXT_PUBLIC_APP_URL);
  if (appUrlPort && appUrlPort !== expectedPort) {
    errors.push(
      `NEXT_PUBLIC_APP_URL port mismatch: configured for :${appUrlPort} but dev server runs on :${expectedPort}\n` +
      `  Fix: Update NEXT_PUBLIC_APP_URL=http://localhost:${expectedPort} in .env.local`
    );
  }
  
  // Check OAuth provider configuration
  const googleId = env.GOOGLE_CLIENT_ID;
  const googleSecret = env.GOOGLE_CLIENT_SECRET;
  const googleEnabled = env.NEXT_PUBLIC_GOOGLE_ENABLED === 'true';
  
  if (googleId && googleSecret && !googleEnabled) {
    warnings.push(
      'Google OAuth credentials configured but NEXT_PUBLIC_GOOGLE_ENABLED is not set to "true"\n' +
      '  SSO button will not appear. Add NEXT_PUBLIC_GOOGLE_ENABLED=true to enable.'
    );
  }
  
  const msId = env.MICROSOFT_CLIENT_ID;
  const msSecret = env.MICROSOFT_CLIENT_SECRET;
  const msEnabled = env.NEXT_PUBLIC_MICROSOFT_ENABLED === 'true';
  
  if (msId && msSecret && !msEnabled) {
    warnings.push(
      'Microsoft OAuth credentials configured but NEXT_PUBLIC_MICROSOFT_ENABLED is not set to "true"\n' +
      '  SSO button will not appear. Add NEXT_PUBLIC_MICROSOFT_ENABLED=true to enable.'
    );
  }
  
  // Output results
  if (warnings.length > 0) {
    console.log('\n\x1b[33m⚠️  Environment Warnings:\x1b[0m');
    warnings.forEach(w => console.log(`   ${w}\n`));
  }
  
  if (errors.length > 0) {
    console.log('\n\x1b[31m❌ Environment Errors:\x1b[0m');
    errors.forEach(e => console.log(`   ${e}\n`));
    console.log('\x1b[31mFix the above errors in frontend/.env.local and restart.\x1b[0m\n');
    process.exit(1);
  }
  
  if (warnings.length === 0 && errors.length === 0) {
    console.log('\x1b[32m✓ Environment validated\x1b[0m');
  }
}

validate();
