# Troubleshooting Guide

Common issues and solutions for JiraFlow frontend development.

## Table of Contents

- [Development Issues](#development-issues)
- [Build Errors](#build-errors)
- [Test Failures](#test-failures)
- [Runtime Errors](#runtime-errors)
- [Authentication Issues](#authentication-issues)
- [Styling Issues](#styling-issues)
- [Performance Issues](#performance-issues)
- [Deployment Issues](#deployment-issues)

---

## Development Issues

### "Module not found" Error

**Symptom:**
```
Module not found: Can't resolve '@/components/...'
```

**Solutions:**

1. Check path alias in `tsconfig.json`:
```json
{
  "compilerOptions": {
    "paths": {
      "@/*": ["./*"]
    }
  }
}
```

2. Restart TypeScript server in VS Code:
   - `Cmd/Ctrl + Shift + P` → "TypeScript: Restart TS Server"

3. Delete `.next` and restart:
```bash
rm -rf .next
npm run dev
```

---

### Next.js Dev Server Won't Start

**Symptom:**
```
Error: listen EADDRINUSE: address already in use :::3000
```

**Solutions:**

1. Kill existing process:
```bash
# Windows
netstat -ano | findstr :3000
taskkill /PID <PID> /F

# Mac/Linux
lsof -i :3000
kill -9 <PID>
```

2. Use different port:
```bash
npm run dev -- -p 3001
```

---

### Hot Reload Not Working

**Symptom:** Changes don't reflect without manual refresh.

**Solutions:**

1. Check for syntax errors in changed files

2. Clear Next.js cache:
```bash
rm -rf .next
npm run dev
```

3. Check `next.config.js` for custom webpack config issues

4. Verify file is saved (check for unsaved indicator)

5. On Windows, check for path length issues:
```bash
# Add to next.config.js
module.exports = {
  webpack: (config) => {
    config.watchOptions = {
      poll: 1000,
      aggregateTimeout: 300,
    };
    return config;
  },
};
```

---

### TypeScript Errors Not Showing

**Symptom:** Type errors don't appear in editor.

**Solutions:**

1. Ensure TypeScript extension is installed in VS Code

2. Check `tsconfig.json` is valid:
```bash
npx tsc --noEmit
```

3. Restart TS server: `Cmd/Ctrl + Shift + P` → "TypeScript: Restart TS Server"

4. Check workspace TypeScript version matches project:
   - Status bar → TypeScript version → "Use Workspace Version"

---

## Build Errors

### "Type error" During Build

**Symptom:**
```
Type error: Property 'x' does not exist on type 'y'
```

**Solutions:**

1. Run type check locally:
```bash
npm run type-check
```

2. Common fixes:
```typescript
// Add type assertion if type is correct but TS doesn't know
const value = data as ExpectedType;

// Add null check
if (data?.property) {
  // use data.property
}

// Use optional chaining
const result = obj?.nested?.value;
```

3. Check for missing type definitions:
```bash
npm install --save-dev @types/package-name
```

---

### Build Fails with Memory Error

**Symptom:**
```
FATAL ERROR: Ineffective mark-compacts near heap limit Allocation failed
```

**Solutions:**

1. Increase Node memory:
```bash
# In package.json
"scripts": {
  "build": "NODE_OPTIONS='--max-old-space-size=4096' next build"
}
```

2. Check for circular dependencies:
```bash
npx madge --circular src/
```

3. Analyze bundle size:
```bash
npm run analyze
```

---

### "Window is not defined"

**Symptom:**
```
ReferenceError: window is not defined
```

**Cause:** Code using browser APIs during server-side rendering.

**Solutions:**

1. Use dynamic import with `ssr: false`:
```typescript
import dynamic from 'next/dynamic';

const BrowserOnlyComponent = dynamic(
  () => import('@/components/browser-only'),
  { ssr: false }
);
```

2. Check for window in useEffect:
```typescript
useEffect(() => {
  // Browser-only code here
  window.addEventListener('resize', handler);
}, []);
```

3. Guard browser APIs:
```typescript
if (typeof window !== 'undefined') {
  // Browser-only code
}
```

---

## Test Failures

### "Cannot find module" in Tests

**Symptom:**
```
Cannot find module '@/lib/api' from 'src/components/...'
```

**Solutions:**

1. Check `jest.config.js` has module aliases:
```javascript
module.exports = {
  moduleNameMapper: {
    '^@/(.*)$': '<rootDir>/$1',
  },
};
```

2. Clear Jest cache:
```bash
npm test -- --clearCache
```

---

### Tests Timeout

**Symptom:**
```
Timeout - Async callback was not invoked within 5000ms
```

**Solutions:**

1. Increase timeout for specific test:
```typescript
it('slow operation', async () => {
  // test code
}, 10000); // 10 second timeout
```

2. Check for unresolved promises:
```typescript
// Bad - promise never resolves
await waitFor(() => {
  expect(screen.getByText('Never appears')).toBeInTheDocument();
});

// Good - add timeout handling
await waitFor(
  () => {
    expect(screen.getByText('Text')).toBeInTheDocument();
  },
  { timeout: 3000 }
);
```

3. Ensure mock APIs return:
```typescript
// Missing return causes timeout
mockFetch.mockImplementation(() =>
  Promise.resolve({ json: () => Promise.resolve(data) })
);
```

---

### "act(...) Warning"

**Symptom:**
```
Warning: An update to Component inside a test was not wrapped in act(...)
```

**Solutions:**

1. Use `userEvent` from our test utils (already wrapped):
```typescript
const { user } = render(<Component />);
await user.click(button);
```

2. Wait for state updates:
```typescript
await waitFor(() => {
  expect(screen.getByText('Updated')).toBeInTheDocument();
});
```

3. For hook tests:
```typescript
import { act } from '@testing-library/react';

act(() => {
  result.current.updateState();
});
```

---

## Runtime Errors

### "Hydration Mismatch"

**Symptom:**
```
Error: Hydration failed because the initial UI does not match what was rendered on the server.
```

**Causes & Solutions:**

1. **Date/time differences:**
```typescript
// Bad
<span>{new Date().toLocaleDateString()}</span>

// Good - use useEffect for client-only values
const [date, setDate] = useState<string>('');
useEffect(() => {
  setDate(new Date().toLocaleDateString());
}, []);
```

2. **Browser extensions:** Disable extensions that modify DOM

3. **Invalid HTML nesting:**
```tsx
// Bad
<p><div>Content</div></p>

// Good
<div><div>Content</div></div>
```

4. **Conditional rendering based on window:**
```typescript
// Bad
{typeof window !== 'undefined' && <Component />}

// Good
const [mounted, setMounted] = useState(false);
useEffect(() => setMounted(true), []);
if (!mounted) return null;
```

---

### "Too Many Re-renders"

**Symptom:**
```
Error: Too many re-renders. React limits the number of renders to prevent an infinite loop.
```

**Solutions:**

1. Don't call setState during render:
```typescript
// Bad
function Component() {
  const [count, setCount] = useState(0);
  setCount(count + 1); // Causes infinite loop

// Good
function Component() {
  const [count, setCount] = useState(0);
  useEffect(() => {
    setCount(count + 1);
  }, []); // Only runs once
```

2. Check useEffect dependencies:
```typescript
// Bad - object recreated every render
useEffect(() => {}, [{ key: 'value' }]);

// Good - use primitive or memoize
const config = useMemo(() => ({ key: 'value' }), []);
useEffect(() => {}, [config]);
```

---

## Authentication Issues

### Login Redirects to Login Page

**Symptom:** After successful login, user is redirected back to login.

**Solutions:**

1. Check session callback in `auth.ts`:
```typescript
callbacks: {
  session: ({ session, token }) => {
    session.user.id = token.sub;
    return session;
  },
}
```

2. Verify cookies are being set (check DevTools → Application → Cookies)

3. Check `NEXTAUTH_URL` matches actual URL:
```env
NEXTAUTH_URL=http://localhost:3000
```

4. Clear cookies and try again

---

### "CSRF Token Mismatch"

**Symptom:**
```
Error: CSRF token mismatch
```

**Solutions:**

1. Ensure `NEXTAUTH_SECRET` is set:
```env
NEXTAUTH_SECRET=your-secret-here
```

2. Generate new secret:
```bash
openssl rand -base64 32
```

3. Clear browser cookies and retry

---

### SSO Callback Error

**Symptom:** OAuth redirects fail with error.

**Solutions:**

1. Verify callback URL in provider settings matches:
```
https://your-domain.com/api/auth/callback/google
```

2. Check client ID and secret are correct

3. Ensure redirect URI is allowlisted in OAuth provider

---

## Styling Issues

### Tailwind Classes Not Applied

**Symptom:** Tailwind classes don't work.

**Solutions:**

1. Check `tailwind.config.ts` content paths:
```typescript
content: [
  './app/**/*.{js,ts,jsx,tsx}',
  './components/**/*.{js,ts,jsx,tsx}',
],
```

2. Restart dev server after config changes

3. Check for typos in class names

4. Verify `globals.css` imports Tailwind:
```css
@tailwind base;
@tailwind components;
@tailwind utilities;
```

---

### Dark Mode Not Working

**Symptom:** Dark mode styles don't apply.

**Solutions:**

1. Check `tailwind.config.ts`:
```typescript
module.exports = {
  darkMode: 'class', // or 'media'
};
```

2. Verify dark class is on html element:
```tsx
<html className={isDark ? 'dark' : ''}>
```

3. Use correct dark: prefix:
```tsx
<div className="bg-white dark:bg-gray-900">
```

---

## Performance Issues

### Slow Initial Load

**Solutions:**

1. Check bundle size:
```bash
npm run analyze
```

2. Use dynamic imports:
```typescript
const HeavyComponent = dynamic(() => import('./heavy'), {
  loading: () => <Skeleton />,
});
```

3. Optimize images:
```tsx
import Image from 'next/image';
<Image src="/photo.jpg" width={800} height={600} />
```

4. Check for large dependencies:
```bash
npx bundlephobia <package-name>
```

---

### Memory Leaks

**Symptom:** App slows down over time.

**Solutions:**

1. Clean up effects:
```typescript
useEffect(() => {
  const subscription = subscribe();
  return () => subscription.unsubscribe(); // Cleanup!
}, []);
```

2. Cancel fetch requests:
```typescript
useEffect(() => {
  const controller = new AbortController();

  fetch(url, { signal: controller.signal });

  return () => controller.abort();
}, [url]);
```

3. Clear intervals/timeouts:
```typescript
useEffect(() => {
  const id = setInterval(tick, 1000);
  return () => clearInterval(id);
}, []);
```

---

## Deployment Issues

### Build Works Locally, Fails in CI

**Solutions:**

1. Match Node versions:
```yaml
# .github/workflows/ci.yml
- uses: actions/setup-node@v4
  with:
    node-version: '18'
```

2. Use `npm ci` instead of `npm install`:
```yaml
- run: npm ci
```

3. Check environment variables are set in CI

4. Verify case sensitivity (CI is usually Linux):
```typescript
// Bad on CI (Linux is case-sensitive)
import { Component } from './component'; // file is Component.tsx

// Good
import { Component } from './Component';
```

---

### Environment Variables Missing

**Symptom:** Features don't work in production.

**Solutions:**

1. Verify env vars are set in deployment platform

2. Check variable naming:
```env
# Client-side (exposed to browser)
NEXT_PUBLIC_API_URL=https://api.example.com

# Server-side only (NOT exposed)
SECRET_KEY=xxx
```

3. Restart deployment after adding env vars

---

## Getting Help

If you're still stuck:

1. **Search existing issues:** [GitHub Issues](https://github.com/jiraflow/frontend/issues)

2. **Check logs:**
   - Browser console
   - Server terminal
   - Build output

3. **Create minimal reproduction:**
   - Isolate the problem
   - Remove unrelated code
   - Test in clean environment

4. **Ask for help:**
   - Include error message
   - Include reproduction steps
   - Include environment details (Node version, OS, browser)
