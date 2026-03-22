# ADR-004: API Client Design

## Status
Accepted

## Context

We needed an API client layer that provides:
- Type safety for requests and responses
- Automatic retry for transient failures
- Request cancellation support
- Consistent error handling
- Easy mocking for tests

Options considered:
1. Custom fetch wrapper
2. Axios
3. ky
4. GraphQL client (Apollo/urql)

## Decision

We built a **custom fetch wrapper** with these features:

### Type-Safe API Functions
```typescript
export const billingApi = {
  getPlans: () => request<Plan[]>('/billing/plans'),
  getCurrentSubscription: () => request<Subscription>('/billing/subscription'),
};
```

### Automatic Retry
```typescript
// GET requests retry 3 times with exponential backoff
// Mutations don't retry (to avoid duplicate operations)
const maxRetries = isIdempotent ? 3 : 0;
```

### Error Classes
```typescript
class ApiError extends Error {
  isRetryable: boolean;
  isAuthError: boolean;
  // etc.
}
```

### Request Cancellation
```typescript
const controller = new AbortController();
const data = await billingApi.getPlans({ signal: controller.signal });
// Later: controller.abort();
```

## Consequences

### Positive
- Full control over behavior
- Type safety end-to-end
- Consistent error handling patterns
- Easy to test with mock factories
- No external dependencies
- Small bundle impact

### Negative
- Must maintain ourselves
- Missing some advanced features (interceptors, etc.)
- Need to implement features as needed

### Error Handling Pattern
```typescript
try {
  await authApi.login(credentials);
} catch (error) {
  if (error instanceof ApiError) {
    if (error.isAuthError) {
      // Handle 401
    } else if (error.isRateLimited) {
      // Handle 429, use Retry-After header
    }
  }
}
```

## Alternatives Considered

### Axios
- Pros: Popular, feature-rich, interceptors
- Cons: Large bundle, fetch is sufficient for our needs

### ky
- Pros: Modern fetch wrapper, small
- Cons: Another dependency, we need custom retry logic anyway

### GraphQL
- Pros: Type generation, flexible queries
- Cons: Backend is REST, overkill for our API

## Migration Path

If we need more features:
1. Could wrap with ky for additional features
2. Could add interceptor pattern
3. Could generate types from OpenAPI spec

## References
- [Fetch API](https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API)
- [Retry patterns](https://docs.microsoft.com/en-us/azure/architecture/patterns/retry)
