/**
 * @fileoverview Tests for security headers configuration
 */

import {
  DEFAULT_CSP_DIRECTIVES,
  STRIPE_CSP_ADDITIONS,
  GOOGLE_ANALYTICS_CSP_ADDITIONS,
  DEFAULT_PERMISSIONS_POLICY,
  mergeCspDirectives,
  buildCspHeader,
  buildPermissionsPolicy,
  createSecurityHeaders,
  createDefaultSecurityHeaders,
  generateCspNonce,
  buildCspWithNonce,
  validateCspDirectives,
  type CspDirectives,
} from '@/lib/security/headers';

describe('DEFAULT_CSP_DIRECTIVES', () => {
  it('should have restrictive defaults', () => {
    expect(DEFAULT_CSP_DIRECTIVES['default-src']).toEqual(["'self'"]);
    expect(DEFAULT_CSP_DIRECTIVES['object-src']).toEqual(["'none'"]);
    expect(DEFAULT_CSP_DIRECTIVES['frame-src']).toEqual(["'none'"]);
    expect(DEFAULT_CSP_DIRECTIVES['frame-ancestors']).toEqual(["'none'"]);
  });

  it('should allow necessary Next.js patterns', () => {
    expect(DEFAULT_CSP_DIRECTIVES['script-src']).toContain("'self'");
    expect(DEFAULT_CSP_DIRECTIVES['script-src']).toContain("'unsafe-inline'");
    expect(DEFAULT_CSP_DIRECTIVES['style-src']).toContain("'unsafe-inline'");
  });

  it('should enable upgrade-insecure-requests', () => {
    expect(DEFAULT_CSP_DIRECTIVES['upgrade-insecure-requests']).toBe(true);
  });
});

describe('STRIPE_CSP_ADDITIONS', () => {
  it('should include Stripe domains', () => {
    expect(STRIPE_CSP_ADDITIONS['script-src']).toContain('js.stripe.com');
    expect(STRIPE_CSP_ADDITIONS['frame-src']).toContain('js.stripe.com');
    expect(STRIPE_CSP_ADDITIONS['frame-src']).toContain('hooks.stripe.com');
    expect(STRIPE_CSP_ADDITIONS['connect-src']).toContain('https://api.stripe.com');
  });
});

describe('GOOGLE_ANALYTICS_CSP_ADDITIONS', () => {
  it('should include Google Analytics domains', () => {
    expect(GOOGLE_ANALYTICS_CSP_ADDITIONS['script-src']).toContain(
      'www.googletagmanager.com'
    );
    expect(GOOGLE_ANALYTICS_CSP_ADDITIONS['script-src']).toContain(
      'www.google-analytics.com'
    );
    expect(GOOGLE_ANALYTICS_CSP_ADDITIONS['connect-src']).toContain(
      'analytics.google.com'
    );
  });
});

describe('DEFAULT_PERMISSIONS_POLICY', () => {
  it('should disable sensitive features', () => {
    expect(DEFAULT_PERMISSIONS_POLICY.camera).toEqual([]);
    expect(DEFAULT_PERMISSIONS_POLICY.microphone).toEqual([]);
    expect(DEFAULT_PERMISSIONS_POLICY.geolocation).toEqual([]);
    expect(DEFAULT_PERMISSIONS_POLICY['interest-cohort']).toEqual([]);
  });
});

describe('mergeCspDirectives', () => {
  it('should merge arrays from multiple sources', () => {
    const base: CspDirectives = {
      'script-src': ["'self'"],
      'connect-src': ["'self'"],
    };

    const addition: Partial<CspDirectives> = {
      'script-src': ['cdn.example.com'],
      'img-src': ['images.example.com'],
    };

    const result = mergeCspDirectives(base, addition);

    expect(result['script-src']).toEqual(["'self'", 'cdn.example.com']);
    expect(result['connect-src']).toEqual(["'self'"]);
    expect(result['img-src']).toEqual(['images.example.com']);
  });

  it('should deduplicate values', () => {
    const base: CspDirectives = {
      'script-src': ["'self'", 'cdn.example.com'],
    };

    const addition: Partial<CspDirectives> = {
      'script-src': ["'self'", 'other.com'],
    };

    const result = mergeCspDirectives(base, addition);

    expect(result['script-src']).toEqual(["'self'", 'cdn.example.com', 'other.com']);
  });

  it('should handle multiple additions', () => {
    const base: CspDirectives = { 'script-src': ["'self'"] };
    const add1: Partial<CspDirectives> = { 'script-src': ['cdn1.com'] };
    const add2: Partial<CspDirectives> = { 'script-src': ['cdn2.com'] };

    const result = mergeCspDirectives(base, add1, add2);

    expect(result['script-src']).toEqual(["'self'", 'cdn1.com', 'cdn2.com']);
  });

  it('should handle boolean directives', () => {
    const base: CspDirectives = {
      'upgrade-insecure-requests': true,
    };

    const addition: Partial<CspDirectives> = {
      'block-all-mixed-content': true,
    };

    const result = mergeCspDirectives(base, addition);

    expect(result['upgrade-insecure-requests']).toBe(true);
    expect(result['block-all-mixed-content']).toBe(true);
  });

  it('should not mutate original objects', () => {
    const base: CspDirectives = { 'script-src': ["'self'"] };
    const original = { ...base, 'script-src': [...base['script-src']!] };

    mergeCspDirectives(base, { 'script-src': ['cdn.com'] });

    expect(base).toEqual(original);
  });
});

describe('buildCspHeader', () => {
  it('should build CSP header string', () => {
    const directives: CspDirectives = {
      'default-src': ["'self'"],
      'script-src': ["'self'", 'cdn.example.com'],
    };

    const result = buildCspHeader(directives);

    expect(result).toContain("default-src 'self'");
    expect(result).toContain("script-src 'self' cdn.example.com");
    expect(result).toContain('; ');
  });

  it('should handle boolean directives', () => {
    const directives: CspDirectives = {
      'default-src': ["'self'"],
      'upgrade-insecure-requests': true,
    };

    const result = buildCspHeader(directives);

    expect(result).toContain('upgrade-insecure-requests');
    expect(result).not.toContain('upgrade-insecure-requests true');
  });

  it('should skip empty arrays', () => {
    const directives: CspDirectives = {
      'default-src': ["'self'"],
      'script-src': [],
    };

    const result = buildCspHeader(directives);

    expect(result).not.toContain('script-src');
  });

  it('should build valid CSP with all directives', () => {
    const result = buildCspHeader(DEFAULT_CSP_DIRECTIVES);

    expect(result).toContain("default-src 'self'");
    expect(result).toContain("script-src 'self' 'unsafe-inline'");
    expect(result).toContain("object-src 'none'");
    expect(result).toContain('upgrade-insecure-requests');
  });
});

describe('buildPermissionsPolicy', () => {
  it('should build permissions policy string', () => {
    const permissions = {
      camera: [],
      microphone: [],
      geolocation: ['self'],
    };

    const result = buildPermissionsPolicy(permissions);

    expect(result).toContain('camera=()');
    expect(result).toContain('microphone=()');
    expect(result).toContain('geolocation=(self)');
  });

  it('should handle multiple allowlist values', () => {
    const permissions = {
      fullscreen: ['self', 'https://example.com'],
    };

    const result = buildPermissionsPolicy(permissions);

    expect(result).toBe('fullscreen=(self https://example.com)');
  });

  it('should build default permissions policy', () => {
    const result = buildPermissionsPolicy(DEFAULT_PERMISSIONS_POLICY);

    expect(result).toContain('camera=()');
    expect(result).toContain('microphone=()');
    expect(result).toContain('interest-cohort=()');
  });
});

describe('createSecurityHeaders', () => {
  it('should create HSTS header by default', () => {
    const headers = createSecurityHeaders();

    const hsts = headers.find((h) => h.key === 'Strict-Transport-Security');
    expect(hsts).toBeDefined();
    expect(hsts?.value).toContain('max-age=31536000');
    expect(hsts?.value).toContain('includeSubDomains');
  });

  it('should create CSP header when provided', () => {
    const headers = createSecurityHeaders({
      csp: DEFAULT_CSP_DIRECTIVES,
    });

    const csp = headers.find((h) => h.key === 'Content-Security-Policy');
    expect(csp).toBeDefined();
    expect(csp?.value).toContain("default-src 'self'");
  });

  it('should create X-Frame-Options header', () => {
    const headers = createSecurityHeaders();

    const xfo = headers.find((h) => h.key === 'X-Frame-Options');
    expect(xfo).toBeDefined();
    expect(xfo?.value).toBe('DENY');
  });

  it('should allow SAMEORIGIN for X-Frame-Options', () => {
    const headers = createSecurityHeaders({ frameOptions: 'SAMEORIGIN' });

    const xfo = headers.find((h) => h.key === 'X-Frame-Options');
    expect(xfo?.value).toBe('SAMEORIGIN');
  });

  it('should create X-Content-Type-Options header', () => {
    const headers = createSecurityHeaders();

    const xcto = headers.find((h) => h.key === 'X-Content-Type-Options');
    expect(xcto).toBeDefined();
    expect(xcto?.value).toBe('nosniff');
  });

  it('should create X-XSS-Protection header', () => {
    const headers = createSecurityHeaders();

    const xss = headers.find((h) => h.key === 'X-XSS-Protection');
    expect(xss).toBeDefined();
    expect(xss?.value).toBe('1; mode=block');
  });

  it('should create Referrer-Policy header', () => {
    const headers = createSecurityHeaders();

    const rp = headers.find((h) => h.key === 'Referrer-Policy');
    expect(rp).toBeDefined();
    expect(rp?.value).toBe('strict-origin-when-cross-origin');
  });

  it('should allow custom referrer policy', () => {
    const headers = createSecurityHeaders({
      referrerPolicy: 'no-referrer',
    });

    const rp = headers.find((h) => h.key === 'Referrer-Policy');
    expect(rp?.value).toBe('no-referrer');
  });

  it('should create Permissions-Policy header when provided', () => {
    const headers = createSecurityHeaders({
      permissionsPolicy: DEFAULT_PERMISSIONS_POLICY,
    });

    const pp = headers.find((h) => h.key === 'Permissions-Policy');
    expect(pp).toBeDefined();
    expect(pp?.value).toContain('camera=()');
  });

  it('should create COEP header when provided', () => {
    const headers = createSecurityHeaders({ coep: 'require-corp' });

    const coep = headers.find((h) => h.key === 'Cross-Origin-Embedder-Policy');
    expect(coep).toBeDefined();
    expect(coep?.value).toBe('require-corp');
  });

  it('should create COOP header when provided', () => {
    const headers = createSecurityHeaders({ coop: 'same-origin' });

    const coop = headers.find((h) => h.key === 'Cross-Origin-Opener-Policy');
    expect(coop).toBeDefined();
    expect(coop?.value).toBe('same-origin');
  });

  it('should create CORP header when provided', () => {
    const headers = createSecurityHeaders({ corp: 'same-site' });

    const corp = headers.find((h) => h.key === 'Cross-Origin-Resource-Policy');
    expect(corp).toBeDefined();
    expect(corp?.value).toBe('same-site');
  });

  it('should allow disabling headers', () => {
    const headers = createSecurityHeaders({
      hsts: false,
      frameOptions: false,
      contentTypeOptions: false,
      xssProtection: false,
    });

    expect(headers.find((h) => h.key === 'Strict-Transport-Security')).toBeUndefined();
    expect(headers.find((h) => h.key === 'X-Frame-Options')).toBeUndefined();
    expect(headers.find((h) => h.key === 'X-Content-Type-Options')).toBeUndefined();
    expect(headers.find((h) => h.key === 'X-XSS-Protection')).toBeUndefined();
  });

  it('should configure HSTS with custom options', () => {
    const headers = createSecurityHeaders({
      hsts: { maxAge: 86400, includeSubDomains: false, preload: true },
    });

    const hsts = headers.find((h) => h.key === 'Strict-Transport-Security');
    expect(hsts?.value).toContain('max-age=86400');
    expect(hsts?.value).not.toContain('includeSubDomains');
    expect(hsts?.value).toContain('preload');
  });
});

describe('createDefaultSecurityHeaders', () => {
  it('should create comprehensive security headers', () => {
    const headers = createDefaultSecurityHeaders();

    expect(headers.find((h) => h.key === 'Content-Security-Policy')).toBeDefined();
    expect(headers.find((h) => h.key === 'Strict-Transport-Security')).toBeDefined();
    expect(headers.find((h) => h.key === 'X-Frame-Options')).toBeDefined();
    expect(headers.find((h) => h.key === 'X-Content-Type-Options')).toBeDefined();
    expect(headers.find((h) => h.key === 'Permissions-Policy')).toBeDefined();
  });

  it('should merge additional CSP directives', () => {
    const headers = createDefaultSecurityHeaders({
      'script-src': ['cdn.example.com'],
    });

    const csp = headers.find((h) => h.key === 'Content-Security-Policy');
    expect(csp?.value).toContain('cdn.example.com');
    expect(csp?.value).toContain("'self'"); // Original preserved
  });

  it('should work with Stripe additions', () => {
    const headers = createDefaultSecurityHeaders(STRIPE_CSP_ADDITIONS);

    const csp = headers.find((h) => h.key === 'Content-Security-Policy');
    expect(csp?.value).toContain('js.stripe.com');
  });
});

describe('generateCspNonce', () => {
  it('should generate base64-encoded nonce', () => {
    const nonce = generateCspNonce();

    expect(nonce).toBeDefined();
    expect(nonce.length).toBeGreaterThan(0);
    // Base64 pattern
    expect(nonce).toMatch(/^[A-Za-z0-9+/=]+$/);
  });

  it('should generate unique nonces', () => {
    const nonces = new Set<string>();
    for (let i = 0; i < 100; i++) {
      nonces.add(generateCspNonce());
    }
    expect(nonces.size).toBe(100);
  });
});

describe('buildCspWithNonce', () => {
  it('should add nonce to script-src', () => {
    const directives: CspDirectives = {
      'script-src': ["'self'"],
    };

    const result = buildCspWithNonce(directives, 'test-nonce');

    expect(result).toContain("'nonce-test-nonce'");
    expect(result).toContain("'self'");
  });

  it('should remove unsafe-inline when adding nonce', () => {
    const directives: CspDirectives = {
      'script-src': ["'self'", "'unsafe-inline'"],
    };

    const result = buildCspWithNonce(directives, 'test-nonce');

    expect(result).not.toContain("'unsafe-inline'");
    expect(result).toContain("'nonce-test-nonce'");
  });

  it('should not mutate original directives', () => {
    const directives: CspDirectives = {
      'script-src': ["'self'", "'unsafe-inline'"],
    };
    const original = { ...directives, 'script-src': [...directives['script-src']!] };

    buildCspWithNonce(directives, 'nonce');

    expect(directives).toEqual(original);
  });
});

describe('validateCspDirectives', () => {
  it('should warn about unsafe-inline without nonce', () => {
    const warnings = validateCspDirectives({
      'script-src': ["'self'", "'unsafe-inline'"],
    });

    expect(warnings.some(w => w.includes("'unsafe-inline'") && w.includes('nonce'))).toBe(true);
  });

  it('should not warn about unsafe-inline with nonce', () => {
    const warnings = validateCspDirectives({
      'script-src': ["'self'", "'unsafe-inline'", "'nonce-abc123'"],
    });

    expect(warnings.some(w => w.includes("'unsafe-inline'") && w.includes('without nonce'))).toBe(false);
  });

  it('should warn about unsafe-eval', () => {
    const warnings = validateCspDirectives({
      'script-src': ["'self'", "'unsafe-eval'"],
    });

    expect(warnings.some(w => w.includes("'unsafe-eval'"))).toBe(true);
  });

  it('should warn about wildcard', () => {
    const warnings = validateCspDirectives({
      'script-src': ['*'],
    });

    expect(warnings.some(w => w.includes("'*'"))).toBe(true);
  });

  it('should warn about missing default-src', () => {
    const warnings = validateCspDirectives({
      'script-src': ["'self'"],
    });

    expect(warnings).toContain(expect.stringContaining('default-src'));
  });

  it('should warn about missing object-src none', () => {
    const warnings = validateCspDirectives({
      'default-src': ["'self'"],
    });

    expect(warnings).toContain(expect.stringContaining("object-src to 'none'"));
  });

  it('should return no warnings for secure config', () => {
    const warnings = validateCspDirectives({
      'default-src': ["'self'"],
      'script-src': ["'self'", "'nonce-abc123'"],
      'object-src': ["'none'"],
    });

    expect(warnings).toHaveLength(0);
  });
});
