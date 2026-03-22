# ADR-005: Testing Strategy

## Status
Accepted

## Context

We needed a testing strategy that:
- Catches bugs before production
- Provides confidence for refactoring
- Runs quickly in CI
- Is maintainable long-term
- Covers critical user paths

## Decision

We implement a **testing pyramid** with three layers:

### 1. Unit Tests (Jest)
- Test utilities, hooks, and pure functions
- Fast, isolated, many tests
- ~70% of test coverage

### 2. Component Tests (React Testing Library)
- Test components in isolation
- Focus on user behavior, not implementation
- Mock API responses
- ~25% of test coverage

### 3. E2E Tests (Playwright)
- Test critical user flows
- Run against real application
- Few but comprehensive
- ~5% of test coverage

### Testing Philosophy
```typescript
// Good: Test behavior
test('shows error when login fails', async () => {
  mockApiError('/auth/login', 401, 'Invalid credentials');
  await user.click(submitButton);
  expect(screen.getByText(/invalid/i)).toBeInTheDocument();
});

// Bad: Test implementation
test('calls setState with error', () => {
  expect(setError).toHaveBeenCalledWith('Invalid credentials');
});
```

## Consequences

### Positive
- Fast feedback loop (unit tests run in seconds)
- High confidence from E2E tests
- Tests document expected behavior
- Easy to refactor with test safety net
- Good developer experience with RTL

### Negative
- E2E tests are slower and flakier
- Need to maintain test utilities
- Mocking can drift from real API

### Test File Organization
```
__tests__/
├── components/     # Component tests
├── lib/           # Unit tests
└── utils/         # Test utilities, mocks
e2e/               # Playwright tests
```

### Test Utilities
```typescript
// Consistent rendering with providers
import { render, screen, createMockUser } from '@/__tests__/utils';

// Mock factories for consistent test data
const user = createMockUser({ email: 'test@example.com' });
```

## Alternatives Considered

### Enzyme
- Pros: Familiar to some
- Cons: Encourages testing implementation, deprecated

### Cypress for E2E
- Pros: Great DX, time-travel debugging
- Cons: Slower than Playwright, limited browser support

### Vitest
- Pros: Faster, better ESM support
- Cons: Less mature ecosystem, Jest works fine

## Guidelines

1. **Write tests first** for bug fixes (TDD)
2. **Test behavior**, not implementation
3. **Use accessible queries** (getByRole, getByLabelText)
4. **Mock at boundaries** (API, not internal functions)
5. **Keep tests focused** (one concept per test)

## References
- [Testing Library Guiding Principles](https://testing-library.com/docs/guiding-principles)
- [Playwright Best Practices](https://playwright.dev/docs/best-practices)
