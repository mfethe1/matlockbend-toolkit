# ADR-001: Next.js App Router

## Status
Accepted

## Context

We needed to choose a React framework for the JiraFlow frontend. Key requirements:
- Server-side rendering for SEO (marketing pages)
- Fast client-side navigation
- API routes for backend proxying
- TypeScript support
- Strong ecosystem and community

Options considered:
1. Next.js (Pages Router)
2. Next.js (App Router)
3. Remix
4. Vite + React Router

## Decision

We chose **Next.js 14+ with App Router** because:

1. **Server Components**: Reduces client-side JavaScript, improves performance
2. **Streaming**: Better loading states with Suspense boundaries
3. **Layouts**: Shared layouts without re-rendering
4. **Route Groups**: Clean organization of marketing vs dashboard routes
5. **Parallel Routes**: Support for complex UI patterns
6. **Industry standard**: Widely adopted, extensive documentation

## Consequences

### Positive
- Improved SEO for marketing pages
- Better initial load performance
- Cleaner code organization with route groups
- Built-in image and font optimization
- Easy API route proxying to backend

### Negative
- Learning curve for Server Components mental model
- Some libraries not yet compatible with RSC
- More complex caching behavior to understand
- `'use client'` directive needed for interactive components

### Migration Path
- App Router is stable as of Next.js 13.4
- Can incrementally migrate from Pages Router if needed
- Vercel provides excellent deployment support

## Alternatives Considered

### Remix
- Pros: Excellent data loading patterns, nested routes
- Cons: Smaller ecosystem, less Vercel integration

### Vite + React Router
- Pros: Faster dev server, more control
- Cons: No SSR out of box, more setup required

## References
- [Next.js App Router Docs](https://nextjs.org/docs/app)
- [Server Components RFC](https://github.com/reactjs/rfcs/blob/main/text/0188-server-components.md)
