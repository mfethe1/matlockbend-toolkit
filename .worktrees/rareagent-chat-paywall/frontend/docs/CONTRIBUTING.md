# Contributing Guide

Welcome to JiraFlow! This guide will help you get started contributing to the frontend.

## Table of Contents

- [Development Setup](#development-setup)
- [Development Workflow](#development-workflow)
- [Code Standards](#code-standards)
- [Testing](#testing)
- [Pull Request Process](#pull-request-process)
- [Common Tasks](#common-tasks)

## Development Setup

### Prerequisites

- Node.js 18+
- npm 9+
- Git

### Initial Setup

```bash
# Clone the repository
git clone https://github.com/yourorg/jiraflow.git
cd jiraflow/frontend

# Install dependencies
npm install

# Copy environment variables
cp .env.example .env.local

# Start development server
npm run dev
```

### Environment Variables

Create `.env.local` with:

```bash
# API
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1

# Auth
NEXTAUTH_URL=http://localhost:3000
NEXTAUTH_SECRET=your-dev-secret

# Stripe (test keys)
NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY=pk_test_your_publishable_key
STRIPE_SECRET_KEY=sk_test_your_secret_key

# OAuth (optional for local dev)
GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_CLIENT_SECRET=your-google-client-secret
```

### IDE Setup

**VS Code** (recommended):

Install these extensions:
- ESLint
- Prettier
- Tailwind CSS IntelliSense
- TypeScript Importer

Settings (`.vscode/settings.json`):
```json
{
  "editor.formatOnSave": true,
  "editor.defaultFormatter": "esbenp.prettier-vscode",
  "editor.codeActionsOnSave": {
    "source.fixAll.eslint": true
  }
}
```

## Development Workflow

### Branch Naming

```
feature/description    # New features
fix/description        # Bug fixes
refactor/description   # Code improvements
docs/description       # Documentation
test/description       # Test additions
```

### Commit Messages

Follow [Conventional Commits](https://conventionalcommits.org/):

```
feat: add subscription cancellation flow
fix: resolve login form validation error
refactor: extract billing hooks into separate module
docs: update API documentation
test: add unit tests for useSubscription hook
chore: update dependencies
```

### Development Commands

```bash
# Start dev server
npm run dev

# Run tests
npm test                 # All tests
npm test -- --watch      # Watch mode
npm test -- path/to/test # Specific test

# Linting & formatting
npm run lint             # Check lint errors
npm run lint:fix         # Auto-fix lint errors
npm run format           # Format with Prettier

# Type checking
npm run typecheck

# Build
npm run build            # Production build
npm run analyze          # Bundle analysis

# Storybook
npm run storybook        # Start Storybook
npm run build-storybook  # Build static Storybook
```

## Code Standards

### TypeScript

- Use strict mode
- Explicit return types on exported functions
- Prefer `interface` over `type` for object shapes
- Use `unknown` over `any`

```typescript
// Good
interface User {
  id: string;
  email: string;
}

export function getUser(id: string): Promise<User> {
  return api.get(`/users/${id}`);
}

// Bad
export const getUser = (id: any) => api.get(`/users/${id}`);
```

### React Components

- Use function components
- Colocate types with components
- Use named exports
- Add JSDoc comments

```typescript
/**
 * Displays user subscription status
 */
interface SubscriptionBadgeProps {
  /** Subscription status */
  status: 'active' | 'canceled' | 'past_due';
  /** Additional CSS classes */
  className?: string;
}

export function SubscriptionBadge({ status, className }: SubscriptionBadgeProps) {
  return (
    <Badge className={className} variant={getVariant(status)}>
      {status}
    </Badge>
  );
}
```

### Hooks

- Prefix with `use`
- Return objects for multiple values
- Document parameters and return values

```typescript
/**
 * Manages subscription state and actions
 * @returns Subscription data and mutation functions
 */
export function useSubscription() {
  const query = useQuery({ /* ... */ });
  const cancelMutation = useMutation({ /* ... */ });

  return {
    subscription: query.data,
    isLoading: query.isLoading,
    cancel: cancelMutation.mutate,
    isCanceling: cancelMutation.isPending,
  };
}
```

### File Organization

```
components/
└── billing/
    ├── index.ts              # Barrel export
    ├── subscription-card.tsx # Component
    ├── subscription-card.test.tsx # Tests (optional, prefer __tests__)
    └── subscription-card.stories.tsx # Storybook
```

### Import Order

```typescript
// 1. React/Next
import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';

// 2. External libraries
import { useQuery } from '@tanstack/react-query';
import { z } from 'zod';

// 3. Internal absolute imports
import { Button } from '@/components/ui/button';
import { useAuth } from '@/lib/hooks';

// 4. Relative imports
import { SubscriptionBadge } from './subscription-badge';

// 5. Types
import type { Subscription } from '@/lib/api';
```

## Testing

### Test File Location

```
__tests__/
├── components/
│   └── billing/
│       └── subscription-card.test.tsx
├── lib/
│   └── hooks/
│       └── use-subscription.test.ts
└── utils/
    ├── mock-factories.ts
    ├── test-utils.tsx
    └── api-mocks.ts
```

### Writing Tests

Use the test utilities:

```typescript
import {
  render,
  screen,
  userEvent,
  waitFor,
  createMockSubscription,
  setupFetchMock,
  mockApiResponse,
} from '@/__tests__/utils';

describe('SubscriptionCard', () => {
  beforeEach(() => {
    setupFetchMock();
  });

  it('displays subscription status', async () => {
    const subscription = createMockSubscription({ status: 'active' });
    mockApiResponse('/billing/subscription', subscription);

    render(<SubscriptionCard />);

    await waitFor(() => {
      expect(screen.getByText(/active/i)).toBeInTheDocument();
    });
  });

  it('handles cancellation', async () => {
    const user = userEvent.setup();
    // ... test implementation
  });
});
```

### Test Patterns

**Component Tests:**
- Test user interactions, not implementation
- Use accessible queries (getByRole, getByLabelText)
- Test loading, error, and success states

**Hook Tests:**
- Use `renderHookWithProviders` from test utils
- Test state transitions
- Test error handling

**API Tests:**
- Use mock factories for consistent data
- Test error responses
- Test retry behavior

### Running Tests

```bash
# All tests
npm test

# Watch mode
npm test -- --watch

# Coverage
npm test -- --coverage

# Specific file
npm test -- subscription-card

# Update snapshots
npm test -- -u
```

## Pull Request Process

### Before Submitting

1. **Run all checks:**
   ```bash
   npm run lint
   npm run typecheck
   npm test
   npm run build
   ```

2. **Write/update tests** for your changes

3. **Update documentation** if needed

4. **Self-review** your changes

### PR Template

```markdown
## Description
Brief description of changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation

## Testing
- [ ] Unit tests added/updated
- [ ] Manual testing performed

## Screenshots (if UI changes)
Before | After

## Checklist
- [ ] Code follows style guidelines
- [ ] Self-reviewed
- [ ] Tests pass
- [ ] Documentation updated
```

### Review Process

1. Create PR against `main`
2. Automated checks run (lint, test, build)
3. Request review from team member
4. Address feedback
5. Squash and merge when approved

## Common Tasks

### Adding a New Component

1. Create component file:
   ```bash
   touch components/feature/my-component.tsx
   ```

2. Add to barrel export:
   ```typescript
   // components/feature/index.ts
   export * from './my-component';
   ```

3. Add tests:
   ```bash
   touch __tests__/components/feature/my-component.test.tsx
   ```

4. Add Storybook story (for UI components):
   ```bash
   touch components/feature/my-component.stories.tsx
   ```

### Adding a New API Endpoint

1. Add types to `lib/api.ts`:
   ```typescript
   export interface NewFeature {
     id: string;
     // ...
   }
   ```

2. Add API function:
   ```typescript
   export const featureApi = {
     getAll: () => request<NewFeature[]>('/features'),
     create: (data: CreateFeatureInput) =>
       request<NewFeature>('/features', { method: 'POST', body: JSON.stringify(data) }),
   };
   ```

3. Add React Query hook in `lib/hooks/`:
   ```typescript
   export function useFeatures() {
     return useQuery({
       queryKey: ['features'],
       queryFn: featureApi.getAll,
     });
   }
   ```

4. Add mock factory and API mock for tests

### Adding a New Page

1. Create page file:
   ```bash
   mkdir -p app/(dashboard)/feature
   touch app/(dashboard)/feature/page.tsx
   ```

2. Add metadata:
   ```typescript
   export const metadata: Metadata = {
     title: 'Feature - JiraFlow',
     description: 'Feature description',
   };
   ```

3. Implement page component

### Debugging

**React Query DevTools:**
- Enabled in development
- Shows query state, cache, etc.

**Console Logging:**
```typescript
import { logger } from '@/lib/observability';
logger.debug('Debug info', { context });
```

**Network Issues:**
- Check browser Network tab
- Verify API URL in environment
- Check CORS configuration

## Getting Help

- **Documentation**: `docs/` directory
- **Architecture**: `docs/ARCHITECTURE.md`
- **Slack**: #jiraflow-frontend
- **Issues**: GitHub Issues

## License

This project is proprietary. See LICENSE file.
