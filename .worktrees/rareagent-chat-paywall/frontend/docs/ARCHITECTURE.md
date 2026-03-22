# Frontend Architecture

This document describes the architecture and design decisions for the JiraFlow frontend application.

## Table of Contents

- [Overview](#overview)
- [Technology Stack](#technology-stack)
- [Directory Structure](#directory-structure)
- [Key Patterns](#key-patterns)
- [State Management](#state-management)
- [API Layer](#api-layer)
- [Authentication](#authentication)
- [Styling](#styling)
- [Testing Strategy](#testing-strategy)
- [Performance](#performance)
- [Security](#security)

## Overview

The JiraFlow frontend is a Next.js 14+ application using the App Router. It provides a commercial-grade interface for managing Jira integrations, subscriptions, and team collaboration.

```
┌─────────────────────────────────────────────────────────────────┐
│                        Next.js App Router                        │
├─────────────────────────────────────────────────────────────────┤
│  (marketing)     │    (auth)      │       (dashboard)           │
│  - Landing       │  - Login       │  - Dashboard                │
│  - Pricing       │  - Register    │  - Billing                  │
│  - Features      │  - SSO         │  - Settings                 │
├─────────────────────────────────────────────────────────────────┤
│                     Components Layer                             │
│  ui/ │ auth/ │ billing/ │ pricing/ │ layout/ │ dashboard/       │
├─────────────────────────────────────────────────────────────────┤
│                        Hooks Layer                               │
│  useAuth │ useBilling │ useSubscription │ useOrganization       │
├─────────────────────────────────────────────────────────────────┤
│                         API Layer                                │
│  authApi │ billingApi │ organizationsApi │ validatedRequest     │
├─────────────────────────────────────────────────────────────────┤
│                    Infrastructure Layer                          │
│  security/ │ reliability/ │ observability/ │ validation/        │
└─────────────────────────────────────────────────────────────────┘
```

## Technology Stack

| Category | Technology | Purpose |
|----------|------------|---------|
| Framework | Next.js 14+ | Server/client rendering, routing |
| Language | TypeScript | Type safety |
| Styling | Tailwind CSS | Utility-first styling |
| Components | shadcn/ui | Accessible component primitives |
| State | React Query | Server state management |
| State | Zustand | Client state management |
| Forms | React Hook Form | Form handling |
| Validation | Zod | Schema validation |
| Auth | NextAuth.js | Authentication |
| Payments | Stripe | Payment processing |
| Testing | Jest + RTL | Unit/integration tests |
| E2E | Playwright | End-to-end tests |

## Directory Structure

```
frontend/
├── app/                    # Next.js App Router pages
│   ├── (auth)/            # Auth routes (login, register, sso)
│   ├── (dashboard)/       # Protected dashboard routes
│   ├── (marketing)/       # Public marketing pages
│   ├── api/               # API routes
│   └── layout.tsx         # Root layout
│
├── components/            # React components
│   ├── ui/               # Base UI components (shadcn)
│   ├── auth/             # Authentication components
│   ├── billing/          # Billing/subscription components
│   ├── pricing/          # Pricing display components
│   ├── layout/           # Layout components (nav, footer)
│   └── dashboard/        # Dashboard-specific components
│
├── lib/                   # Core utilities and services
│   ├── api.ts            # API client
│   ├── auth.ts           # NextAuth configuration
│   ├── constants/        # Application constants
│   ├── hooks/            # Custom React hooks
│   ├── observability/    # Logging, analytics, performance
│   ├── reliability/      # Circuit breaker, caching, retry
│   ├── security/         # Rate limiting, input validation
│   ├── store/            # Zustand stores
│   ├── utils.ts          # Utility functions
│   └── validation.ts     # Zod schemas
│
├── __tests__/            # Test files
│   ├── components/       # Component tests
│   ├── lib/              # Utility tests
│   └── utils/            # Test utilities
│
├── public/               # Static assets
├── styles/               # Global styles
└── docs/                 # Documentation
```

## Key Patterns

### Component Organization

Components follow a consistent pattern:

```typescript
/**
 * @fileoverview Component description
 * @module components/category/component-name
 */

'use client'; // If client-side interactivity needed

import { /* dependencies */ } from '...';

// Types
interface ComponentProps {
  // Props with JSDoc comments
}

// Component
export function Component({ prop1, prop2 }: ComponentProps) {
  // Hooks at the top
  const [state, setState] = useState();
  const { data } = useQuery();

  // Event handlers
  const handleAction = () => {};

  // Render
  return (
    <div>...</div>
  );
}
```

### Custom Hooks

Hooks encapsulate reusable logic:

```typescript
// lib/hooks/use-feature.ts
export function useFeature(options?: FeatureOptions) {
  const [state, setState] = useState();

  const action = useCallback(() => {
    // Logic
  }, []);

  return { state, action };
}
```

### API Calls

All API calls go through the typed API client:

```typescript
// Good - using typed API
const user = await authApi.getCurrentUser();

// Good - using React Query hook
const { data: user } = useCurrentUser();

// Bad - direct fetch
const res = await fetch('/api/auth/me');
```

## State Management

### Server State (React Query)

Used for all data fetched from the API:

```typescript
// Fetching
const { data, isLoading, error } = useQuery({
  queryKey: ['subscription'],
  queryFn: () => billingApi.getCurrentSubscription(),
});

// Mutations
const mutation = useMutation({
  mutationFn: billingApi.cancelSubscription,
  onSuccess: () => {
    queryClient.invalidateQueries({ queryKey: ['subscription'] });
  },
});
```

### Client State (Zustand)

Used for UI state and client-only data:

```typescript
// store/ui-store.ts
export const useUIStore = create<UIState>((set) => ({
  sidebarOpen: false,
  toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),
}));
```

### Form State (React Hook Form)

Used for all forms:

```typescript
const form = useForm<FormData>({
  resolver: zodResolver(formSchema),
  defaultValues: { email: '' },
});

const onSubmit = form.handleSubmit(async (data) => {
  await mutation.mutateAsync(data);
});
```

## API Layer

### Request Flow

```
Component → Hook → API Client → Backend
    ↑         ↓
    └── React Query Cache
```

### Error Handling

```typescript
try {
  await authApi.login(credentials);
} catch (error) {
  if (error instanceof ApiError) {
    if (error.isAuthError) {
      // Handle 401
    } else if (error.isRateLimited) {
      // Handle 429
    }
  }
}
```

### Retry Logic

- GET requests: 3 retries with exponential backoff
- Mutations: No automatic retry
- Rate limited: Respects Retry-After header

## Authentication

### Flow

1. User submits credentials
2. NextAuth validates with backend
3. Session stored in HTTP-only cookie
4. Subsequent requests include session

### Protected Routes

```typescript
// app/(dashboard)/layout.tsx
export default async function DashboardLayout({ children }) {
  const session = await getServerSession(authOptions);

  if (!session) {
    redirect('/login');
  }

  return <>{children}</>;
}
```

### SSO Integration

Supports Google, Microsoft, and Okta via OAuth 2.0.

## Styling

### Tailwind Configuration

```typescript
// tailwind.config.ts
export default {
  theme: {
    extend: {
      colors: {
        primary: { /* brand colors */ },
        destructive: { /* error colors */ },
      },
    },
  },
};
```

### Component Variants

Using class-variance-authority (cva):

```typescript
const buttonVariants = cva(
  'inline-flex items-center justify-center rounded-md',
  {
    variants: {
      variant: {
        default: 'bg-primary text-primary-foreground',
        destructive: 'bg-destructive text-destructive-foreground',
      },
      size: {
        default: 'h-10 px-4 py-2',
        sm: 'h-9 px-3',
        lg: 'h-11 px-8',
      },
    },
  }
);
```

## Testing Strategy

### Test Pyramid

```
        ┌─────────┐
        │   E2E   │  Few, critical paths
        ├─────────┤
        │  Integ  │  Component + API
        ├─────────┤
        │  Unit   │  Many, fast, isolated
        └─────────┘
```

### Test Files Location

- Unit tests: `__tests__/lib/`
- Component tests: `__tests__/components/`
- E2E tests: `e2e/`

### Test Utilities

```typescript
import {
  render,
  screen,
  userEvent,
  createMockUser,
  setupFetchMock,
} from '@/__tests__/utils';
```

## Performance

### Optimization Strategies

1. **Code Splitting**: Automatic via Next.js App Router
2. **Image Optimization**: Next.js Image component
3. **Font Optimization**: next/font with subset loading
4. **Bundle Analysis**: `npm run analyze`

### Performance Monitoring

```typescript
import { performanceMonitor } from '@/lib/observability';

// Track custom metrics
const stopTimer = performanceMonitor.startTimer('api-call');
await fetchData();
stopTimer();

// Web Vitals tracked automatically
```

### Performance Budgets

| Metric | Budget |
|--------|--------|
| LCP | < 2.5s |
| FID | < 100ms |
| CLS | < 0.1 |
| Bundle Size | < 200KB (initial) |

## Security

### Input Validation

All inputs validated with Zod schemas:

```typescript
const userInput = sanitizeHtml(rawInput);
const validated = schema.parse(userInput);
```

### Rate Limiting

Client-side rate limiting for sensitive operations:

```typescript
const limiter = rateLimiters.auth;
if (!limiter.canMake()) {
  throw new RateLimitError('Too many attempts');
}
```

### Security Headers

Configured in `next.config.js`:

- Content-Security-Policy
- X-Frame-Options
- X-Content-Type-Options
- Referrer-Policy

### Environment Variables

```bash
# .env.local (never committed)
NEXTAUTH_SECRET=your-secure-random-secret
STRIPE_SECRET_KEY=sk_test_your_secret_key

# .env (safe defaults)
NEXT_PUBLIC_API_URL=/api/v1
```

## Deployment

### Build Process

```bash
npm run build    # Production build
npm run start    # Start production server
```

### Environment Configuration

| Environment | API URL | Features |
|-------------|---------|----------|
| Development | localhost:8000 | All |
| Staging | api.staging.jiraflow.dev | All |
| Production | api.jiraflow.dev | All |

### Health Checks

- `/api/health` - Application health
- `/api/ready` - Readiness probe
