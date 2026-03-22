# ADR-002: State Management Strategy

## Status
Accepted

## Context

We needed a state management solution that handles:
- **Server state**: Data fetched from the API (subscriptions, users, etc.)
- **Client state**: UI state (modals, forms, preferences)
- **Form state**: Complex form handling with validation

Traditional approaches like Redux add significant boilerplate and don't distinguish between server and client state.

## Decision

We use a **multi-library approach**:

1. **React Query (@tanstack/react-query)** for server state
2. **Zustand** for client state
3. **React Hook Form** for form state

### React Query for Server State
```typescript
// Automatic caching, refetching, and synchronization
const { data: subscription } = useQuery({
  queryKey: ['subscription'],
  queryFn: billingApi.getCurrentSubscription,
});
```

### Zustand for Client State
```typescript
// Simple, lightweight stores for UI state
const useUIStore = create((set) => ({
  sidebarOpen: false,
  toggleSidebar: () => set((s) => ({ sidebarOpen: !s.sidebarOpen })),
}));
```

### React Hook Form for Forms
```typescript
// Performant form handling with validation
const form = useForm({
  resolver: zodResolver(schema),
});
```

## Consequences

### Positive
- Clear separation of concerns
- Automatic cache invalidation and background refetching
- Minimal boilerplate compared to Redux
- Excellent TypeScript support
- Small bundle size (Zustand is ~1KB)
- React Query DevTools for debugging

### Negative
- Three libraries to learn instead of one
- Need to understand when to use which
- Some overlap in capabilities

### Guidelines
- API data → React Query
- UI state (modals, sidebars) → Zustand
- Forms → React Hook Form
- Local component state → useState

## Alternatives Considered

### Redux Toolkit
- Pros: Single solution, familiar to many
- Cons: More boilerplate, doesn't handle server state caching well

### Jotai/Recoil
- Pros: Atomic state model
- Cons: Overkill for our use case

### SWR
- Pros: Simple, from Vercel
- Cons: Less features than React Query for mutations

## References
- [React Query Docs](https://tanstack.com/query)
- [Zustand Docs](https://github.com/pmndrs/zustand)
- [React Hook Form Docs](https://react-hook-form.com/)
