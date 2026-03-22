# ADR-003: Component Library Choice

## Status
Accepted

## Context

We needed a component library that provides:
- Accessible, production-ready components
- Customizable styling to match our brand
- TypeScript support
- Good developer experience
- Not tied to a specific design system

Options considered:
1. shadcn/ui + Radix UI
2. Chakra UI
3. Material UI (MUI)
4. Ant Design
5. Build from scratch

## Decision

We chose **shadcn/ui** built on **Radix UI primitives** because:

1. **Copy-paste model**: Components are copied into our codebase, not installed as dependencies
2. **Full control**: We own the code and can modify anything
3. **Radix primitives**: Accessible, unstyled components as foundation
4. **Tailwind CSS**: Uses Tailwind for styling, which we already use
5. **No vendor lock-in**: Easy to modify or replace components

### How it works
```bash
# Components are added to our codebase
npx shadcn-ui@latest add button

# Creates: components/ui/button.tsx
# We own this file and can modify it
```

## Consequences

### Positive
- Full ownership of component code
- Easy to customize for our brand
- Excellent accessibility (Radix)
- Small bundle size (only include what we use)
- Type-safe with TypeScript
- Great documentation

### Negative
- Must maintain components ourselves
- Updates require manual migration
- Less out-of-the-box components than MUI
- Need to build some complex components

### Component Organization
```
components/
└── ui/           # shadcn/ui components
    ├── button.tsx
    ├── dialog.tsx
    ├── input.tsx
    └── ...
```

## Alternatives Considered

### Chakra UI
- Pros: Good DX, accessible, themeable
- Cons: Runtime CSS-in-JS, larger bundle

### Material UI
- Pros: Comprehensive, mature
- Cons: Opinionated design, hard to customize

### Ant Design
- Pros: Enterprise-focused, comprehensive
- Cons: Heavy, Chinese-first documentation

### Build from scratch
- Pros: Full control
- Cons: Massive time investment, accessibility challenges

## References
- [shadcn/ui](https://ui.shadcn.com/)
- [Radix UI](https://www.radix-ui.com/)
- [Tailwind CSS](https://tailwindcss.com/)
