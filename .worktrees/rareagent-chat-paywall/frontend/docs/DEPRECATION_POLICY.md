# Deprecation Policy

Guidelines for deprecating features, APIs, and components in the JiraFlow frontend.

## Table of Contents

- [Overview](#overview)
- [Deprecation Process](#deprecation-process)
- [Communication](#communication)
- [Timeline](#timeline)
- [Code Patterns](#code-patterns)
- [Current Deprecations](#current-deprecations)

---

## Overview

### Why Deprecate?

We deprecate code when:
- Better alternatives exist
- Patterns are outdated or insecure
- APIs are being redesigned
- Dependencies are being replaced
- Technical debt needs addressing

### Principles

1. **No surprise removals** - Always deprecate before removing
2. **Clear migration path** - Provide alternatives and guidance
3. **Reasonable timeline** - Give teams time to migrate
4. **Backwards compatibility** - Deprecated code continues to work

---

## Deprecation Process

### Step 1: Proposal

Create an issue or ADR documenting:
- What is being deprecated
- Why it's being deprecated
- What replaces it
- Proposed timeline
- Migration effort estimate

### Step 2: Approval

Deprecations require approval from:
- Frontend tech lead (all deprecations)
- Security team (security-related)
- Product (user-facing changes)

### Step 3: Implementation

1. Add deprecation warnings
2. Update documentation
3. Create migration guide
4. Announce to team

### Step 4: Migration Period

- Support both old and new during migration
- Track usage of deprecated code
- Assist teams with migration
- Address blocking issues

### Step 5: Removal

- Remove deprecated code after timeline
- Update CHANGELOG
- Verify no remaining usage

---

## Communication

### Announcement Channels

| Audience | Channel |
|----------|---------|
| Internal team | Slack #frontend-dev |
| All developers | Engineering newsletter |
| External users | Release notes, changelog |

### Announcement Template

```markdown
## Deprecation Notice: [Feature/Component Name]

**Deprecated in:** v1.5.0
**Removal planned:** v2.0.0
**Migration deadline:** [Date]

### What's Changing
[Brief description of what's being deprecated]

### Why
[Reason for deprecation]

### Migration Path
[How to migrate to the new approach]

### Resources
- Migration guide: [link]
- New documentation: [link]
- Questions: [contact/channel]
```

---

## Timeline

### Standard Deprecation Timeline

| Phase | Duration | Actions |
|-------|----------|---------|
| Announcement | Week 0 | Add warnings, document, announce |
| Migration | 2-4 weeks | Support migration, track usage |
| Warning escalation | Week 4 | Console warnings in dev |
| Removal | Major version | Remove deprecated code |

### Expedited Timeline (Security)

| Phase | Duration | Actions |
|-------|----------|---------|
| Announcement | Day 0 | Immediate notification |
| Migration | 1 week | Priority support |
| Removal | Next release | Remove ASAP |

### Extended Timeline (Major Features)

| Phase | Duration | Actions |
|-------|----------|---------|
| Announcement | Week 0 | Comprehensive documentation |
| Migration | 1-3 months | Dedicated support |
| Soft removal | 3 months | Feature flag off by default |
| Hard removal | 6 months | Complete removal |

---

## Code Patterns

### Deprecating a Function

```typescript
/**
 * @deprecated Use `newFunction` instead. Will be removed in v2.0.0.
 * @see newFunction
 */
export function oldFunction(param: string): void {
  if (process.env.NODE_ENV === 'development') {
    console.warn(
      'Warning: oldFunction is deprecated. Use newFunction instead. ' +
      'See migration guide: https://docs.example.com/migrate-old-function'
    );
  }
  // Original implementation or call to new function
  return newFunction(param);
}

export function newFunction(param: string): void {
  // New implementation
}
```

### Deprecating a Component

```tsx
import { useEffect } from 'react';

/**
 * @deprecated Use `NewComponent` instead. Will be removed in v2.0.0.
 */
export function OldComponent(props: OldComponentProps) {
  useEffect(() => {
    if (process.env.NODE_ENV === 'development') {
      console.warn(
        'Warning: <OldComponent> is deprecated. Use <NewComponent> instead.'
      );
    }
  }, []);

  // Render using new component or original implementation
  return <NewComponent {...transformProps(props)} />;
}
```

### Deprecating a Prop

```tsx
interface ButtonProps {
  /** @deprecated Use `variant` instead */
  type?: 'primary' | 'secondary';
  variant?: 'default' | 'outline' | 'ghost';
}

export function Button({ type, variant, ...props }: ButtonProps) {
  useEffect(() => {
    if (type && process.env.NODE_ENV === 'development') {
      console.warn(
        'Warning: Button `type` prop is deprecated. Use `variant` instead.'
      );
    }
  }, [type]);

  // Map old prop to new
  const resolvedVariant = variant ?? (type === 'primary' ? 'default' : 'outline');

  return <button className={getVariantClass(resolvedVariant)} {...props} />;
}
```

### Deprecating a Hook

```typescript
/**
 * @deprecated Use `useNewData` instead. Will be removed in v2.0.0.
 */
export function useOldData() {
  useEffect(() => {
    if (process.env.NODE_ENV === 'development') {
      console.warn(
        'Warning: useOldData is deprecated. Use useNewData instead.'
      );
    }
  }, []);

  // Call new hook internally
  return useNewData();
}
```

### Deprecating an Export

```typescript
// lib/index.ts

// Current export
export { newUtility } from './utilities';

// Deprecated re-export with warning
export { oldUtility } from './deprecated/old-utility';

// deprecated/old-utility.ts
/** @deprecated Import from '@/lib/utilities' instead */
export { newUtility as oldUtility } from '../utilities';
```

---

## ESLint Rules

### Warn on Deprecated Usage

```javascript
// .eslintrc.js
module.exports = {
  rules: {
    'deprecation/deprecation': 'warn',
  },
};
```

### Custom Rule for Project Deprecations

```javascript
// eslint-rules/no-deprecated-imports.js
module.exports = {
  rules: {
    'no-deprecated-imports': {
      create(context) {
        const deprecatedImports = {
          '@/lib/old-api': '@/lib/api',
          '@/components/OldButton': '@/components/ui/button',
        };

        return {
          ImportDeclaration(node) {
            const source = node.source.value;
            if (deprecatedImports[source]) {
              context.report({
                node,
                message: `'${source}' is deprecated. Use '${deprecatedImports[source]}' instead.`,
              });
            }
          },
        };
      },
    },
  },
};
```

---

## Tracking Deprecation Usage

### Console Warning Tracking

```typescript
// lib/deprecation.ts
const warnedDeprecations = new Set<string>();

export function warnDeprecation(id: string, message: string): void {
  if (process.env.NODE_ENV !== 'development') return;
  if (warnedDeprecations.has(id)) return;

  warnedDeprecations.add(id);
  console.warn(`[DEPRECATED] ${message}`);

  // Optionally track in analytics
  analytics.track('deprecation_warning', { id, message });
}
```

### Usage in Components

```typescript
import { warnDeprecation } from '@/lib/deprecation';

export function OldComponent() {
  warnDeprecation(
    'old-component',
    'OldComponent is deprecated. Use NewComponent instead. ' +
    'Migration guide: https://docs.example.com/migrate'
  );

  return <NewComponent />;
}
```

---

## Current Deprecations

### Active Deprecations

| Item | Deprecated In | Removal In | Replacement |
|------|---------------|------------|-------------|
| - | - | - | - |

### Recently Removed

| Item | Removed In | Was Replaced By |
|------|------------|-----------------|
| - | - | - |

### Planned Deprecations

| Item | Planned For | Reason |
|------|-------------|--------|
| - | - | - |

---

## Migration Guides

When deprecating significant features, create a dedicated migration guide:

### Migration Guide Template

```markdown
# Migrating from [Old] to [New]

## Overview
Brief description of the change and why it's happening.

## Timeline
- Deprecated: v1.5.0 (January 2025)
- Removal: v2.0.0 (July 2025)

## Quick Migration

### Before
\`\`\`tsx
// Old usage
<OldComponent prop="value" />
\`\`\`

### After
\`\`\`tsx
// New usage
<NewComponent newProp="value" />
\`\`\`

## Step-by-Step Migration

1. **Find usages**
   \`\`\`bash
   grep -r "OldComponent" src/
   \`\`\`

2. **Update imports**
   \`\`\`diff
   - import { OldComponent } from '@/components/old';
   + import { NewComponent } from '@/components/new';
   \`\`\`

3. **Update props**
   | Old Prop | New Prop | Notes |
   |----------|----------|-------|
   | `prop` | `newProp` | Renamed |
   | `removed` | - | No longer needed |

4. **Test changes**
   Run affected tests and verify visually.

## Common Issues

### Issue 1
Problem description and solution.

## Getting Help
- Slack: #frontend-help
- Migration support: [contact]
```

---

## Exceptions

### When to Skip Deprecation

1. **Security vulnerabilities** - Remove immediately with notice
2. **Internal-only code** - Can be removed without deprecation period
3. **Unused code** - Verify no usage, then remove
4. **Bug fixes** - Fixing incorrect behavior isn't deprecation

### Emergency Removal Process

1. Create issue documenting reason
2. Get security/legal approval if needed
3. Remove code
4. Communicate immediately
5. Provide emergency migration support
