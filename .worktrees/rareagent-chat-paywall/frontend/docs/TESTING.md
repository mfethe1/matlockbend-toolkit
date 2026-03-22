# Testing Guide

Comprehensive testing strategies, patterns, and utilities for the JiraFlow frontend.

## Table of Contents

- [Overview](#overview)
- [Test Structure](#test-structure)
- [Running Tests](#running-tests)
- [Test Utilities](#test-utilities)
- [Mock Factories](#mock-factories)
- [Component Testing](#component-testing)
- [Hook Testing](#hook-testing)
- [API Mocking](#api-mocking)
- [E2E Testing](#e2e-testing)
- [Coverage Requirements](#coverage-requirements)
- [Best Practices](#best-practices)

---

## Overview

We use a multi-layered testing strategy:

| Layer | Tool | Purpose | Speed |
|-------|------|---------|-------|
| Unit | Jest | Individual functions, utilities | Fast |
| Component | React Testing Library | UI components in isolation | Fast |
| Integration | Jest + RTL | Components with providers | Medium |
| E2E | Playwright | Full user flows | Slow |

### Testing Philosophy

1. **Test behavior, not implementation** - Focus on what users see and do
2. **Prefer integration over unit tests** - More confidence, less mocking
3. **Use real data structures** - Mock factories produce realistic test data
4. **Test accessibility** - Every interactive component should be accessible

---

## Test Structure

```
__tests__/
├── components/           # Component tests
│   ├── auth/             # Auth component tests
│   ├── billing/          # Billing component tests
│   └── pricing/          # Pricing component tests
├── lib/                  # Library/utility tests
│   ├── hooks/            # Custom hook tests
│   ├── reliability/      # Reliability module tests
│   └── observability/    # Observability tests
├── pages/                # Page integration tests
├── utils/                # Test utilities
│   ├── mock-factories.ts # Data factories
│   ├── test-utils.tsx    # Render utilities
│   ├── api-mocks.ts      # API mocking
│   └── hook-utils.tsx    # Hook testing
└── e2e/                  # End-to-end tests (Playwright)
```

### Naming Conventions

```
ComponentName.test.tsx     # Component tests
function-name.test.ts      # Utility tests
use-hook-name.test.ts      # Hook tests
feature.spec.ts            # E2E tests
```

---

## Running Tests

### Commands

```bash
# Run all tests
npm test

# Run tests in watch mode
npm run test:watch

# Run specific test file
npm test -- --testPathPattern="login-form"

# Run tests matching a pattern
npm test -- --testNamePattern="submits form"

# Run with coverage
npm run test:coverage

# Run E2E tests
npm run test:e2e

# Run E2E tests with UI
npm run test:e2e:ui
```

### CI Configuration

Tests run automatically on:
- Pull request creation/update
- Push to main branch
- Scheduled nightly runs (full E2E suite)

---

## Test Utilities

### Custom Render

Our `render` function wraps components with all necessary providers:

```typescript
import { render, screen } from '@/__tests__/utils';

test('renders with providers', () => {
  render(<MyComponent />);
  expect(screen.getByText('Hello')).toBeInTheDocument();
});
```

### With Session

```typescript
import { render, mockSession } from '@/__tests__/utils';

// Authenticated user
render(<Dashboard />, { session: mockSession });

// Unauthenticated
render(<Dashboard />, { session: null });

// Custom user
render(<Dashboard />, {
  session: {
    user: { id: 'custom', email: 'custom@test.com', name: 'Custom' },
    expires: new Date(Date.now() + 86400000).toISOString(),
  },
});
```

### User Events

```typescript
import { render, screen } from '@/__tests__/utils';

test('handles click', async () => {
  const { user } = render(<Button onClick={handleClick} />);

  await user.click(screen.getByRole('button'));

  expect(handleClick).toHaveBeenCalled();
});
```

### Form Helpers

```typescript
import { render, screen, fillFormByLabel, submitForm } from '@/__tests__/utils';

test('submits form', async () => {
  const { user } = render(<LoginForm />);

  await fillFormByLabel(user, {
    'Email': 'test@example.com',
    'Password': 'password123',
  });

  await submitForm(user, /sign in/i);

  expect(mockLogin).toHaveBeenCalled();
});
```

### Waiting Utilities

```typescript
import { waitForLoadingToFinish, waitFor } from '@/__tests__/utils';

test('loads data', async () => {
  render(<DataComponent />);

  // Wait for loading spinners to disappear
  await waitForLoadingToFinish();

  // Wait for specific condition
  await waitFor(() => {
    expect(screen.getByText('Data loaded')).toBeInTheDocument();
  });
});
```

### Mock Browser APIs

```typescript
import { mockMatchMedia, mockIntersectionObserver, mockResizeObserver } from '@/__tests__/utils';

beforeEach(() => {
  mockMatchMedia(false); // Desktop viewport
  mockIntersectionObserver();
  mockResizeObserver();
});
```

---

## Mock Factories

Generate consistent test data with factory functions:

### Basic Usage

```typescript
import {
  createMockUser,
  createMockOrganization,
  createMockSubscription,
} from '@/__tests__/utils';

// Default mock
const user = createMockUser();

// With overrides
const adminUser = createMockUser({
  email: 'admin@example.com',
  role: 'admin',
});

// Create related data
const org = createMockOrganization({ plan: 'team' });
const subscription = createMockSubscription({ plan_id: 'team' });
```

### Available Factories

| Factory | Creates |
|---------|---------|
| `createMockUser()` | User object |
| `createMockOrganization()` | Organization |
| `createMockOrganizationMember()` | Team member |
| `createMockPlan()` | Pricing plan |
| `createMockPlans()` | All plans (Free, Starter, Team, Enterprise) |
| `createMockSubscription()` | Active subscription |
| `createMockTrialSubscription()` | Trial subscription |
| `createMockUsageStats()` | Usage statistics |
| `createMockInvoice()` | Single invoice |
| `createMockInvoices(n)` | Multiple invoices |
| `createMockAuthResponse()` | Login response |
| `createMockCheckoutSession()` | Stripe checkout |
| `createMockPortalSession()` | Stripe billing portal |
| `createMockRegistrationData()` | Registration form data |
| `createMockLoginData()` | Login form data |

### Reset Between Tests

```typescript
import { resetIdCounter } from '@/__tests__/utils';

beforeEach(() => {
  resetIdCounter(); // Ensures consistent IDs
});
```

---

## Component Testing

### Basic Component Test

```typescript
import { render, screen } from '@/__tests__/utils';
import { PlanCard } from '@/components/pricing/plan-card';
import { createMockPlan } from '@/__tests__/utils';

describe('PlanCard', () => {
  const mockPlan = createMockPlan({ name: 'Starter', price_monthly: 99 });

  it('displays plan name and price', () => {
    render(<PlanCard plan={mockPlan} onSelect={jest.fn()} />);

    expect(screen.getByText('Starter')).toBeInTheDocument();
    expect(screen.getByText('$99')).toBeInTheDocument();
  });

  it('calls onSelect when button clicked', async () => {
    const onSelect = jest.fn();
    const { user } = render(<PlanCard plan={mockPlan} onSelect={onSelect} />);

    await user.click(screen.getByRole('button', { name: /select/i }));

    expect(onSelect).toHaveBeenCalledWith(mockPlan.id);
  });

  it('shows popular badge when isPopular', () => {
    const popularPlan = createMockPlan({ is_popular: true });
    render(<PlanCard plan={popularPlan} onSelect={jest.fn()} />);

    expect(screen.getByText(/popular/i)).toBeInTheDocument();
  });
});
```

### Testing Forms

```typescript
import { render, screen, fillFormByLabel, submitForm, waitFor } from '@/__tests__/utils';
import { LoginForm } from '@/components/auth/login-form';

describe('LoginForm', () => {
  it('validates required fields', async () => {
    const { user } = render(<LoginForm />);

    await submitForm(user, /sign in/i);

    expect(screen.getByText(/email is required/i)).toBeInTheDocument();
    expect(screen.getByText(/password is required/i)).toBeInTheDocument();
  });

  it('validates email format', async () => {
    const { user } = render(<LoginForm />);

    await fillFormByLabel(user, { 'Email': 'invalid-email' });
    await submitForm(user, /sign in/i);

    expect(screen.getByText(/invalid email/i)).toBeInTheDocument();
  });

  it('submits valid form', async () => {
    const onSubmit = jest.fn();
    const { user } = render(<LoginForm onSubmit={onSubmit} />);

    await fillFormByLabel(user, {
      'Email': 'test@example.com',
      'Password': 'password123',
    });
    await submitForm(user, /sign in/i);

    await waitFor(() => {
      expect(onSubmit).toHaveBeenCalledWith({
        email: 'test@example.com',
        password: 'password123',
      });
    });
  });
});
```

### Testing Loading States

```typescript
import { render, screen, waitForLoadingToFinish } from '@/__tests__/utils';

it('shows loading state then content', async () => {
  render(<DataComponent />);

  // Verify loading state
  expect(screen.getByTestId('loading-spinner')).toBeInTheDocument();

  // Wait for loading to finish
  await waitForLoadingToFinish();

  // Verify content
  expect(screen.getByText('Data loaded')).toBeInTheDocument();
});
```

### Testing Error States

```typescript
import { render, screen, waitFor } from '@/__tests__/utils';
import { setupFetchMock } from '@/__tests__/utils';

it('displays error message on failure', async () => {
  setupFetchMock({ error: 'Network error' });

  render(<DataComponent />);

  await waitFor(() => {
    expect(screen.getByRole('alert')).toHaveTextContent(/network error/i);
  });
});
```

---

## Hook Testing

### Basic Hook Test

```typescript
import { renderHook, waitFor } from '@testing-library/react';
import { renderHookWithProviders } from '@/__tests__/utils';
import { useSubscription } from '@/lib/hooks';

describe('useSubscription', () => {
  it('fetches subscription data', async () => {
    const { result } = renderHookWithProviders(() => useSubscription());

    // Initially loading
    expect(result.current.isLoading).toBe(true);

    // Wait for data
    await waitFor(() => {
      expect(result.current.isLoading).toBe(false);
    });

    // Verify data
    expect(result.current.data).toMatchObject({
      plan_name: expect.any(String),
      status: expect.any(String),
    });
  });
});
```

### Testing Hook with Actions

```typescript
import { renderHookWithProviders, act } from '@/__tests__/utils';
import { useBillingStore } from '@/lib/store';

describe('useBillingStore', () => {
  it('updates billing interval', () => {
    const { result } = renderHookWithProviders(() => useBillingStore());

    expect(result.current.isYearly).toBe(false);

    act(() => {
      result.current.setIsYearly(true);
    });

    expect(result.current.isYearly).toBe(true);
  });
});
```

---

## API Mocking

### Setup Fetch Mock

```typescript
import { setupFetchMock, setupFetchMockOnce } from '@/__tests__/utils';
import { createMockUser, createMockSubscription } from '@/__tests__/utils';

// Mock all fetch calls
beforeEach(() => {
  setupFetchMock({
    '/api/v1/auth/me': createMockUser(),
    '/api/v1/billing/subscription': createMockSubscription(),
  });
});

// Mock single response
it('handles API response', async () => {
  setupFetchMockOnce('/api/v1/user', createMockUser({ name: 'Test' }));

  render(<UserProfile />);

  await waitFor(() => {
    expect(screen.getByText('Test')).toBeInTheDocument();
  });
});
```

### Mock API Errors

```typescript
import { setupFetchMockError } from '@/__tests__/utils';

it('handles API error', async () => {
  setupFetchMockError('/api/v1/data', 500, 'Internal Server Error');

  render(<DataComponent />);

  await waitFor(() => {
    expect(screen.getByRole('alert')).toBeInTheDocument();
  });
});
```

### Mock Network Failure

```typescript
import { setupNetworkError } from '@/__tests__/utils';

it('handles network failure', async () => {
  setupNetworkError();

  render(<DataComponent />);

  await waitFor(() => {
    expect(screen.getByText(/connection failed/i)).toBeInTheDocument();
  });
});
```

---

## E2E Testing

### Playwright Configuration

E2E tests are in the `e2e/` directory and use Playwright.

```typescript
// e2e/auth.spec.ts
import { test, expect } from '@playwright/test';

test.describe('Authentication', () => {
  test('user can log in', async ({ page }) => {
    await page.goto('/login');

    await page.fill('[name="email"]', 'test@example.com');
    await page.fill('[name="password"]', 'password123');
    await page.click('button[type="submit"]');

    await expect(page).toHaveURL('/dashboard');
    await expect(page.getByText('Welcome')).toBeVisible();
  });
});
```

### Page Object Pattern

```typescript
// e2e/pages/login.page.ts
import { Page } from '@playwright/test';

export class LoginPage {
  constructor(private page: Page) {}

  async goto() {
    await this.page.goto('/login');
  }

  async login(email: string, password: string) {
    await this.page.fill('[name="email"]', email);
    await this.page.fill('[name="password"]', password);
    await this.page.click('button[type="submit"]');
  }
}

// e2e/auth.spec.ts
import { LoginPage } from './pages/login.page';

test('user can log in', async ({ page }) => {
  const loginPage = new LoginPage(page);
  await loginPage.goto();
  await loginPage.login('test@example.com', 'password123');

  await expect(page).toHaveURL('/dashboard');
});
```

---

## Coverage Requirements

### Minimum Thresholds

```javascript
// jest.config.js
module.exports = {
  coverageThreshold: {
    global: {
      branches: 70,
      functions: 70,
      lines: 80,
      statements: 80,
    },
    // Critical paths have higher requirements
    './lib/auth/': {
      branches: 90,
      functions: 90,
      lines: 90,
    },
    './lib/api.ts': {
      branches: 85,
      functions: 85,
      lines: 85,
    },
  },
};
```

### Coverage Reports

```bash
# Generate coverage report
npm run test:coverage

# View HTML report
open coverage/lcov-report/index.html
```

### What to Cover

| Priority | Category | Target |
|----------|----------|--------|
| Critical | Auth, Payments, API | 90%+ |
| High | Forms, Validation | 85%+ |
| Medium | UI Components | 70%+ |
| Low | Utilities, Helpers | 60%+ |

---

## Best Practices

### 1. Test User Behavior

```typescript
// Bad - testing implementation
expect(component.state.isOpen).toBe(true);

// Good - testing behavior
expect(screen.getByRole('dialog')).toBeVisible();
```

### 2. Use Accessible Queries

```typescript
// Preference order (most to least preferred):
screen.getByRole('button', { name: /submit/i });  // Best
screen.getByLabelText(/email/i);                   // Good
screen.getByPlaceholderText(/enter email/i);       // OK
screen.getByText(/submit/i);                       // OK
screen.getByTestId('submit-button');               // Last resort
```

### 3. Avoid Test IDs When Possible

```typescript
// Bad
<button data-testid="submit">Submit</button>
screen.getByTestId('submit');

// Good
<button>Submit</button>
screen.getByRole('button', { name: /submit/i });
```

### 4. One Assertion Per Concept

```typescript
// Bad - multiple unrelated assertions
it('works', () => {
  expect(screen.getByText('Title')).toBeInTheDocument();
  expect(screen.getByText('Description')).toBeInTheDocument();
  expect(handleClick).not.toHaveBeenCalled();
  await user.click(button);
  expect(handleClick).toHaveBeenCalled();
});

// Good - focused tests
it('displays title and description', () => {
  render(<Card />);
  expect(screen.getByText('Title')).toBeInTheDocument();
  expect(screen.getByText('Description')).toBeInTheDocument();
});

it('calls onClick when clicked', async () => {
  const onClick = jest.fn();
  const { user } = render(<Card onClick={onClick} />);
  await user.click(screen.getByRole('button'));
  expect(onClick).toHaveBeenCalled();
});
```

### 5. Arrange-Act-Assert

```typescript
it('increments counter', async () => {
  // Arrange
  const { user } = render(<Counter initialValue={0} />);

  // Act
  await user.click(screen.getByRole('button', { name: /increment/i }));

  // Assert
  expect(screen.getByText('1')).toBeInTheDocument();
});
```

### 6. Test Edge Cases

```typescript
describe('PriceDisplay', () => {
  it('displays zero price as "Free"', () => {
    render(<PriceDisplay amount={0} />);
    expect(screen.getByText('Free')).toBeInTheDocument();
  });

  it('displays negative price with special handling', () => {
    render(<PriceDisplay amount={-1} />);
    expect(screen.getByText('Unlimited')).toBeInTheDocument();
  });

  it('formats large numbers with commas', () => {
    render(<PriceDisplay amount={1000000} />);
    expect(screen.getByText('$1,000,000')).toBeInTheDocument();
  });
});
```

### 7. Clean Up After Tests

```typescript
afterEach(() => {
  jest.clearAllMocks();
  jest.useRealTimers();
  resetIdCounter();
});
```

### 8. Use Descriptive Test Names

```typescript
// Bad
it('works', () => {});
it('test 1', () => {});

// Good
it('displays error message when email is invalid', () => {});
it('disables submit button during form submission', () => {});
it('redirects to dashboard after successful login', () => {});
```

---

## Debugging Tests

### Verbose Output

```bash
npm test -- --verbose
```

### Debug Single Test

```bash
npm test -- --testPathPattern="login" --testNamePattern="submits"
```

### Screen Debug

```typescript
import { screen } from '@/__tests__/utils';

it('debugging test', () => {
  render(<Component />);

  // Print current DOM
  screen.debug();

  // Print specific element
  screen.debug(screen.getByRole('form'));
});
```

### Pause in Playwright

```typescript
test('debug e2e', async ({ page }) => {
  await page.goto('/login');
  await page.pause(); // Opens inspector
});
```
