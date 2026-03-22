# ADR-006: Authentication Approach

## Status
Accepted

## Context

We needed an authentication system that supports:
- Email/password authentication
- SSO (Google, Microsoft, Okta)
- Secure session management
- Protected routes
- Works with our Python backend

## Decision

We use **NextAuth.js** with the following configuration:

### Providers
```typescript
// Email/password via Credentials provider
CredentialsProvider({
  async authorize(credentials) {
    const res = await authApi.login(credentials);
    return res.user;
  }
})

// OAuth providers
GoogleProvider({ clientId, clientSecret }),
MicrosoftProvider({ clientId, clientSecret }),
```

### Session Strategy
- **JWT strategy** for stateless sessions
- Token stored in HTTP-only cookie
- Backend validates token on each request

### Protected Routes
```typescript
// Server-side protection
export default async function DashboardLayout({ children }) {
  const session = await getServerSession(authOptions);
  if (!session) redirect('/login');
  return children;
}
```

## Consequences

### Positive
- Industry-standard library
- Built-in CSRF protection
- Easy SSO integration
- Works well with Next.js App Router
- Active maintenance and security updates

### Negative
- Some complexity for custom backend
- JWT tokens can't be easily revoked
- Need to handle token refresh carefully

### Security Measures
1. **HTTP-only cookies**: Prevents XSS token theft
2. **CSRF tokens**: Prevents cross-site attacks
3. **Secure flag**: Cookies only sent over HTTPS
4. **SameSite=Lax**: Prevents CSRF in most cases

### Session Flow
```
1. User submits credentials
2. NextAuth validates with backend
3. Backend returns user + token
4. NextAuth creates session cookie
5. Subsequent requests include cookie
6. Middleware checks session for protected routes
```

## Alternatives Considered

### Custom JWT implementation
- Pros: Full control
- Cons: Security risks, more code to maintain

### Auth0/Clerk
- Pros: Managed service, less code
- Cons: Vendor lock-in, cost, less control

### Session-based (server-side)
- Pros: Can revoke sessions instantly
- Cons: Requires session store, more backend complexity

## Migration Path

If we need session revocation:
1. Could add Redis session store
2. Could implement token blacklist
3. Could use shorter JWT expiry + refresh tokens

## References
- [NextAuth.js Documentation](https://next-auth.js.org/)
- [OWASP Session Management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
