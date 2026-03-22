# Security Guide

Comprehensive security practices and guidelines for the JiraFlow frontend.

## Table of Contents

- [Security Architecture](#security-architecture)
- [Authentication Security](#authentication-security)
- [Authorization](#authorization)
- [Input Validation](#input-validation)
- [Output Encoding](#output-encoding)
- [API Security](#api-security)
- [Content Security Policy](#content-security-policy)
- [Sensitive Data Handling](#sensitive-data-handling)
- [Dependency Security](#dependency-security)
- [Security Testing](#security-testing)
- [Incident Response](#incident-response)

---

## Security Architecture

### Defense in Depth

```
┌─────────────────────────────────────────────────────────┐
│                    CDN / WAF Layer                       │
│              (DDoS protection, rate limiting)            │
├─────────────────────────────────────────────────────────┤
│                   Next.js Middleware                     │
│        (Auth checks, CSP headers, request validation)    │
├─────────────────────────────────────────────────────────┤
│                    Application Layer                     │
│    (Input validation, output encoding, CSRF protection)  │
├─────────────────────────────────────────────────────────┤
│                      API Layer                           │
│      (Token validation, rate limiting, audit logging)    │
└─────────────────────────────────────────────────────────┘
```

### Security Principles

1. **Least Privilege** - Request only necessary permissions
2. **Defense in Depth** - Multiple layers of security
3. **Fail Secure** - Default to denying access
4. **Secure by Default** - Security enabled out of the box
5. **Zero Trust** - Verify every request

---

## Authentication Security

### Session Management

```typescript
// lib/auth.ts - NextAuth configuration
export const authOptions: NextAuthOptions = {
  session: {
    strategy: 'jwt',
    maxAge: 24 * 60 * 60, // 24 hours
  },
  cookies: {
    sessionToken: {
      name: `__Secure-next-auth.session-token`,
      options: {
        httpOnly: true,
        sameSite: 'lax',
        path: '/',
        secure: process.env.NODE_ENV === 'production',
      },
    },
  },
};
```

### Password Requirements

| Requirement | Minimum |
|-------------|---------|
| Length | 8 characters |
| Uppercase | 1 character |
| Lowercase | 1 character |
| Numbers | 1 digit |
| Special characters | Recommended |

```typescript
// lib/validation.ts
export const passwordSchema = z.string()
  .min(8, 'Password must be at least 8 characters')
  .regex(/[A-Z]/, 'Password must contain an uppercase letter')
  .regex(/[a-z]/, 'Password must contain a lowercase letter')
  .regex(/[0-9]/, 'Password must contain a number');
```

### Brute Force Protection

```typescript
// lib/security/rate-limiter.ts
export const authRateLimiter = new RateLimiter({
  windowMs: 15 * 60 * 1000, // 15 minutes
  maxAttempts: 5,           // 5 attempts per window
  blockDuration: 30 * 60 * 1000, // 30 minute block
});
```

### SSO Security

- OAuth 2.0 with PKCE for public clients
- State parameter validation
- Nonce validation for OpenID Connect
- Strict redirect URI validation

---

## Authorization

### Route Protection

```typescript
// middleware.ts
export function middleware(request: NextRequest) {
  const session = await getToken({ req: request });

  // Protected routes
  if (request.nextUrl.pathname.startsWith('/dashboard')) {
    if (!session) {
      return NextResponse.redirect(new URL('/login', request.url));
    }
  }

  // Admin routes
  if (request.nextUrl.pathname.startsWith('/admin')) {
    if (session?.role !== 'admin') {
      return NextResponse.redirect(new URL('/unauthorized', request.url));
    }
  }
}
```

### Component-Level Authorization

```tsx
// components/auth/require-role.tsx
export function RequireRole({
  role,
  children,
  fallback = null
}: RequireRoleProps) {
  const { data: session } = useSession();

  if (!session || session.user.role !== role) {
    return fallback;
  }

  return children;
}

// Usage
<RequireRole role="admin" fallback={<AccessDenied />}>
  <AdminPanel />
</RequireRole>
```

### API Authorization

```typescript
// Always verify permissions server-side
export async function GET(request: Request) {
  const session = await getServerSession(authOptions);

  if (!session) {
    return Response.json({ error: 'Unauthorized' }, { status: 401 });
  }

  // Verify resource ownership
  const resource = await getResource(params.id);
  if (resource.organizationId !== session.user.organizationId) {
    return Response.json({ error: 'Forbidden' }, { status: 403 });
  }

  return Response.json(resource);
}
```

---

## Input Validation

### Client-Side Validation

```typescript
// lib/validation.ts
import { z } from 'zod';

export const userInputSchema = z.object({
  email: z.string().email().max(255),
  name: z.string().min(1).max(100).regex(/^[a-zA-Z\s'-]+$/),
  bio: z.string().max(500).optional(),
});

// Usage with react-hook-form
const form = useForm({
  resolver: zodResolver(userInputSchema),
});
```

### Server-Side Validation

```typescript
// app/api/users/route.ts
export async function POST(request: Request) {
  const body = await request.json();

  // Always validate on server
  const result = userInputSchema.safeParse(body);
  if (!result.success) {
    return Response.json(
      { errors: result.error.flatten() },
      { status: 400 }
    );
  }

  // Use validated data
  const user = await createUser(result.data);
  return Response.json(user);
}
```

### Sanitization

```typescript
// lib/security/input-validation.ts
import DOMPurify from 'isomorphic-dompurify';

export function sanitizeHtml(dirty: string): string {
  return DOMPurify.sanitize(dirty, {
    ALLOWED_TAGS: ['b', 'i', 'em', 'strong', 'a', 'p', 'br'],
    ALLOWED_ATTR: ['href', 'target', 'rel'],
  });
}

export function sanitizeText(input: string): string {
  return input
    .replace(/[<>]/g, '') // Remove angle brackets
    .trim()
    .slice(0, 10000); // Limit length
}
```

---

## Output Encoding

### React's Built-in Protection

```tsx
// React escapes by default - SAFE
<div>{userInput}</div>

// dangerouslySetInnerHTML - DANGEROUS
// Only use with sanitized content
<div dangerouslySetInnerHTML={{ __html: sanitizeHtml(content) }} />
```

### URL Encoding

```typescript
// Always encode URL parameters
const searchUrl = `/search?q=${encodeURIComponent(userQuery)}`;

// Validate URLs before using
function isValidUrl(url: string): boolean {
  try {
    const parsed = new URL(url);
    return ['http:', 'https:'].includes(parsed.protocol);
  } catch {
    return false;
  }
}
```

### JSON Encoding

```typescript
// Next.js handles JSON encoding in API routes
// For manual encoding:
const safeJson = JSON.stringify(data)
  .replace(/</g, '\\u003c')
  .replace(/>/g, '\\u003e')
  .replace(/&/g, '\\u0026');
```

---

## API Security

### CSRF Protection

NextAuth provides built-in CSRF protection. For custom forms:

```typescript
// Get CSRF token
import { getCsrfToken } from 'next-auth/react';

const csrfToken = await getCsrfToken();

// Include in form
<input type="hidden" name="csrfToken" value={csrfToken} />
```

### Request Validation

```typescript
// middleware.ts
export function middleware(request: NextRequest) {
  // Validate Content-Type
  if (request.method === 'POST') {
    const contentType = request.headers.get('content-type');
    if (!contentType?.includes('application/json')) {
      return Response.json(
        { error: 'Invalid Content-Type' },
        { status: 415 }
      );
    }
  }

  // Validate Origin
  const origin = request.headers.get('origin');
  if (origin && !isAllowedOrigin(origin)) {
    return Response.json(
      { error: 'Invalid origin' },
      { status: 403 }
    );
  }
}
```

### Rate Limiting

```typescript
// API rate limiting per endpoint
const rateLimits = {
  '/api/auth/login': { requests: 5, window: '15m' },
  '/api/auth/register': { requests: 3, window: '1h' },
  '/api/billing/checkout': { requests: 10, window: '1h' },
  default: { requests: 100, window: '1m' },
};
```

---

## Content Security Policy

### CSP Configuration

```typescript
// next.config.js
const securityHeaders = [
  {
    key: 'Content-Security-Policy',
    value: [
      "default-src 'self'",
      "script-src 'self' 'unsafe-inline' js.stripe.com",
      "style-src 'self' 'unsafe-inline'",
      "img-src 'self' data: https:",
      "font-src 'self'",
      "connect-src 'self' https://api.stripe.com wss:",
      "frame-src js.stripe.com",
      "object-src 'none'",
      "base-uri 'self'",
      "form-action 'self'",
      "frame-ancestors 'none'",
      "upgrade-insecure-requests",
    ].join('; '),
  },
  {
    key: 'X-Content-Type-Options',
    value: 'nosniff',
  },
  {
    key: 'X-Frame-Options',
    value: 'DENY',
  },
  {
    key: 'X-XSS-Protection',
    value: '1; mode=block',
  },
  {
    key: 'Referrer-Policy',
    value: 'strict-origin-when-cross-origin',
  },
  {
    key: 'Permissions-Policy',
    value: 'camera=(), microphone=(), geolocation=()',
  },
];
```

### CSP Violation Reporting

```typescript
// Add report-uri directive
"report-uri /api/csp-report"

// app/api/csp-report/route.ts
export async function POST(request: Request) {
  const report = await request.json();

  logger.warn('CSP violation', {
    blockedUri: report['csp-report']['blocked-uri'],
    documentUri: report['csp-report']['document-uri'],
    violatedDirective: report['csp-report']['violated-directive'],
  });

  return new Response(null, { status: 204 });
}
```

---

## Sensitive Data Handling

### Environment Variables

```bash
# Server-side only (NEVER exposed to browser)
DATABASE_URL=...
STRIPE_SECRET_KEY=...
NEXTAUTH_SECRET=...

# Client-side safe (prefixed with NEXT_PUBLIC_)
NEXT_PUBLIC_API_URL=...
NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY=...
```

### Secrets in Code

```typescript
// NEVER do this
const apiKey = 'sk_live_xxx'; // WRONG

// Always use environment variables
const apiKey = process.env.API_KEY; // CORRECT
```

### Logging

```typescript
// NEVER log sensitive data
logger.info('User logged in', {
  userId: user.id,
  email: user.email, // OK - not sensitive
  // password: user.password, // NEVER
  // token: session.token, // NEVER
  // creditCard: payment.card, // NEVER
});

// Mask sensitive data if needed
function maskEmail(email: string): string {
  const [local, domain] = email.split('@');
  return `${local[0]}***@${domain}`;
}
```

### Local Storage

```typescript
// NEVER store sensitive data in localStorage
localStorage.setItem('token', token); // WRONG - XSS vulnerable

// Use httpOnly cookies instead (handled by NextAuth)
// Or use sessionStorage for short-lived data
sessionStorage.setItem('tempState', state); // OK for non-sensitive
```

---

## Dependency Security

### Automated Scanning

```yaml
# .github/workflows/security.yml
name: Security Scan
on:
  push:
    branches: [main]
  schedule:
    - cron: '0 0 * * *' # Daily

jobs:
  audit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: npm audit --audit-level=high

  snyk:
    runs-on: ubuntu-latest
    steps:
      - uses: snyk/actions/node@master
        env:
          SNYK_TOKEN: ${{ secrets.SNYK_TOKEN }}
```

### Dependency Review

Before adding new dependencies:

1. Check npm audit status
2. Review GitHub security advisories
3. Check maintenance status (last update, open issues)
4. Evaluate necessity (can we use existing dep?)
5. Review permissions/access required

### Lock File

```bash
# Always commit package-lock.json
# Use npm ci in CI for reproducible builds
npm ci

# Verify integrity
npm audit signatures
```

---

## Security Testing

### Automated Tests

```typescript
// __tests__/security/xss.test.ts
describe('XSS Prevention', () => {
  it('sanitizes user input in display', () => {
    const malicious = '<script>alert("xss")</script>';
    render(<UserComment content={malicious} />);

    expect(screen.queryByText('alert')).not.toBeInTheDocument();
    expect(document.querySelector('script')).not.toBeInTheDocument();
  });
});

// __tests__/security/auth.test.ts
describe('Authentication', () => {
  it('rejects requests without valid session', async () => {
    const response = await fetch('/api/protected');
    expect(response.status).toBe(401);
  });

  it('rejects expired tokens', async () => {
    const expiredToken = createExpiredToken();
    const response = await fetch('/api/protected', {
      headers: { Authorization: `Bearer ${expiredToken}` },
    });
    expect(response.status).toBe(401);
  });
});
```

### Manual Testing Checklist

- [ ] Test authentication bypass attempts
- [ ] Test authorization for all protected resources
- [ ] Test input validation with malicious payloads
- [ ] Test for XSS in all user input fields
- [ ] Test CSRF protection
- [ ] Test rate limiting
- [ ] Verify security headers in responses
- [ ] Test error messages don't leak sensitive info

### Penetration Testing

Schedule regular penetration tests:
- Quarterly automated scans
- Annual manual penetration test
- Test after major feature releases

---

## Incident Response

### Severity Levels

| Level | Description | Response Time |
|-------|-------------|---------------|
| P1 - Critical | Active exploit, data breach | Immediate |
| P2 - High | Vulnerability with no active exploit | 24 hours |
| P3 - Medium | Limited impact vulnerability | 1 week |
| P4 - Low | Minor security improvement | Next sprint |

### Response Procedure

#### 1. Detection
- Automated alerts
- User reports
- Security researcher disclosure

#### 2. Assessment
- Determine severity
- Identify affected systems
- Estimate impact

#### 3. Containment
- Isolate affected systems
- Revoke compromised credentials
- Enable additional monitoring

#### 4. Eradication
- Patch vulnerability
- Remove malicious code
- Update dependencies

#### 5. Recovery
- Restore systems
- Verify fix
- Monitor for recurrence

#### 6. Post-Incident
- Document incident
- Conduct retrospective
- Update procedures

### Contact Information

| Role | Contact |
|------|---------|
| Security Lead | security@jiraflow.com |
| On-call Engineer | oncall@jiraflow.com |
| Legal/Compliance | legal@jiraflow.com |

### Vulnerability Disclosure

For external reporters:
1. Email security@jiraflow.com
2. Include detailed description
3. Allow 90 days before public disclosure
4. We offer bug bounty for qualifying reports

---

## Security Checklist for PRs

Before merging:

- [ ] No secrets in code
- [ ] Input validation on all user inputs
- [ ] Output encoding where needed
- [ ] Authorization checks for protected resources
- [ ] Rate limiting on sensitive endpoints
- [ ] Security headers configured
- [ ] Dependencies audited
- [ ] Error messages don't leak sensitive info
- [ ] Logging doesn't include sensitive data
- [ ] Tests cover security scenarios
