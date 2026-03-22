# Upgrade & Migration Guide

Guidelines for upgrading dependencies and migrating between versions.

## Table of Contents

- [Upgrade Strategy](#upgrade-strategy)
- [Major Dependency Upgrades](#major-dependency-upgrades)
- [Migration Checklist](#migration-checklist)
- [Rollback Procedures](#rollback-procedures)
- [Version Compatibility](#version-compatibility)

---

## Upgrade Strategy

### Upgrade Frequency

| Type | Frequency | Process |
|------|-----------|---------|
| Security patches | Immediate | Hotfix branch |
| Patch versions | Weekly | Regular PR |
| Minor versions | Bi-weekly | Regular PR |
| Major versions | Quarterly | Dedicated branch + testing |

### Risk Assessment

Before upgrading, assess risk level:

| Risk Level | Criteria | Process |
|------------|----------|---------|
| Low | Patch version, no breaking changes | Direct merge after tests |
| Medium | Minor version, new features | Review changelog, test key flows |
| High | Major version, breaking changes | Dedicated branch, full regression |
| Critical | Framework (Next.js, React) | Spike first, migration plan, staged rollout |

---

## Major Dependency Upgrades

### Next.js Upgrade

#### Pre-upgrade Checklist
- [ ] Read [Next.js upgrade guide](https://nextjs.org/docs/upgrading)
- [ ] Check codemods availability
- [ ] Review breaking changes
- [ ] Backup current working state

#### Upgrade Steps

```bash
# 1. Create upgrade branch
git checkout -b upgrade/nextjs-15

# 2. Update Next.js and React
npm install next@latest react@latest react-dom@latest

# 3. Run codemods if available
npx @next/codemod@latest <transform> <path>

# 4. Update next.config.js for new options
# 5. Fix TypeScript errors
npm run type-check

# 6. Run tests
npm test

# 7. Test manually
npm run dev
# Test: routing, API routes, SSR, ISR, middleware

# 8. Build and verify
npm run build
npm start
```

#### Common Next.js Migration Issues

| Issue | Solution |
|-------|----------|
| `getServerSideProps` changes | Update to new data fetching patterns |
| Middleware changes | Update `middleware.ts` exports |
| Image component changes | Update `next/image` props |
| Font changes | Migrate to `next/font` |

---

### React Upgrade

#### Pre-upgrade Checklist
- [ ] Check React version compatibility with other deps
- [ ] Review [React changelog](https://github.com/facebook/react/releases)
- [ ] Check for deprecated APIs in use

#### Upgrade Steps

```bash
# 1. Update React packages
npm install react@latest react-dom@latest @types/react@latest @types/react-dom@latest

# 2. Check for StrictMode warnings
npm run dev
# Review console for deprecation warnings

# 3. Update deprecated patterns
# - findDOMNode → useRef
# - componentWillMount → useEffect
# - componentWillReceiveProps → useEffect with deps

# 4. Run full test suite
npm test
```

---

### TypeScript Upgrade

#### Upgrade Steps

```bash
# 1. Update TypeScript
npm install typescript@latest

# 2. Check for new strict options
# Review tsconfig.json for new recommended settings

# 3. Fix new type errors
npm run type-check

# 4. Update any type assertions that are now unnecessary
```

#### Common TypeScript Migration Issues

| Version | Common Issues |
|---------|--------------|
| 4.x → 5.x | `moduleResolution: "bundler"`, new decorators |
| 5.x → 5.y | Usually minimal changes |

---

### Tailwind CSS Upgrade

#### Upgrade Steps

```bash
# 1. Update Tailwind and related packages
npm install tailwindcss@latest postcss@latest autoprefixer@latest

# 2. Run upgrade tool if available
npx @tailwindcss/upgrade

# 3. Check for deprecated utilities
npm run build
# Review warnings

# 4. Update tailwind.config.ts for new options
```

#### Tailwind v3 → v4 Migration

```typescript
// v3 config
module.exports = {
  content: ['./app/**/*.tsx'],
  theme: { extend: {} },
}

// v4 uses CSS-based config
// @config "./tailwind.config.ts";
```

---

### shadcn/ui Component Updates

#### Update Individual Components

```bash
# Update specific component
npx shadcn-ui@latest add button --overwrite

# Update all components (use with caution)
npx shadcn-ui@latest add --all --overwrite
```

#### Review Changes Before Overwriting

```bash
# Diff before updating
npx shadcn-ui@latest diff button
```

---

## Migration Checklist

### Before Starting

- [ ] Create dedicated branch: `upgrade/<package>-<version>`
- [ ] Document current working state
- [ ] Review changelog and migration guide
- [ ] Identify breaking changes affecting our code
- [ ] Estimate effort and plan timeline
- [ ] Notify team of upcoming changes

### During Migration

- [ ] Update package(s) incrementally
- [ ] Fix TypeScript errors
- [ ] Fix ESLint errors
- [ ] Update deprecated API usage
- [ ] Run unit tests
- [ ] Run integration tests
- [ ] Run E2E tests
- [ ] Manual testing of critical flows

### After Migration

- [ ] Update documentation if needed
- [ ] Create ADR if significant decision
- [ ] Update CHANGELOG.md
- [ ] Peer review
- [ ] Deploy to staging
- [ ] Monitor for issues
- [ ] Deploy to production
- [ ] Monitor production metrics

---

## Rollback Procedures

### Quick Rollback (Dependency Only)

```bash
# Revert package.json and lock file
git checkout HEAD~1 -- package.json package-lock.json

# Reinstall previous versions
npm ci

# Verify
npm run build
npm test
```

### Full Rollback (With Code Changes)

```bash
# Option 1: Revert merge commit
git revert -m 1 <merge-commit-hash>

# Option 2: Reset to previous state (destructive)
git reset --hard <previous-commit>
git push --force-with-lease  # Requires team coordination

# Option 3: Deploy previous version
# Use deployment platform's rollback feature
```

### Rollback Decision Tree

```
Issue detected in production?
├── Critical (app down, data loss) → Immediate rollback
├── High (major feature broken) → Rollback within 1 hour
├── Medium (minor feature broken) → Hotfix or rollback
└── Low (cosmetic, edge case) → Fix forward
```

---

## Version Compatibility

### Runtime Compatibility Matrix

| JiraFlow | Node.js | React | Next.js | TypeScript |
|----------|---------|-------|---------|------------|
| 1.x | 18.x, 20.x | 18.x | 14.x | 5.x |
| 2.x | 20.x, 22.x | 19.x | 15.x | 5.x |

### Browser Support

| Browser | Minimum Version |
|---------|----------------|
| Chrome | Last 2 versions |
| Firefox | Last 2 versions |
| Safari | Last 2 versions |
| Edge | Last 2 versions |

### Backend API Compatibility

| Frontend | Backend API | Notes |
|----------|-------------|-------|
| 1.x | v1 | Full compatibility |
| 2.x | v1, v2 | v1 deprecated in 2.1 |

---

## Automated Upgrade Tools

### Dependabot Configuration

```yaml
# .github/dependabot.yml
version: 2
updates:
  - package-ecosystem: "npm"
    directory: "/frontend"
    schedule:
      interval: "weekly"
    groups:
      production-dependencies:
        patterns:
          - "*"
        exclude-patterns:
          - "@types/*"
          - "eslint*"
          - "prettier"
      development-dependencies:
        patterns:
          - "@types/*"
          - "eslint*"
          - "prettier"
```

### Renovate Configuration

```json
{
  "extends": ["config:base"],
  "packageRules": [
    {
      "matchUpdateTypes": ["patch"],
      "automerge": true
    },
    {
      "matchPackagePatterns": ["^@types/"],
      "automerge": true
    }
  ]
}
```

---

## Emergency Procedures

### Critical Security Vulnerability

1. **Assess impact** (affected versions, exploitability)
2. **Check if patch available**
3. **If patch available:**
   ```bash
   npm audit fix
   # or
   npm install affected-package@patched-version
   ```
4. **If no patch:**
   - Evaluate workarounds
   - Consider removing/replacing package
   - Implement mitigations
5. **Deploy immediately**
6. **Document in security log**

### Framework Zero-Day

1. **Check official channels** for guidance
2. **Assess if our usage is affected**
3. **Implement recommended mitigations**
4. **Monitor for patch release**
5. **Upgrade as soon as patch available**

---

## Resources

- [Next.js Upgrade Guide](https://nextjs.org/docs/upgrading)
- [React Changelog](https://github.com/facebook/react/releases)
- [TypeScript Release Notes](https://www.typescriptlang.org/docs/handbook/release-notes/overview.html)
- [Tailwind CSS Upgrade Guide](https://tailwindcss.com/docs/upgrade-guide)
- [npm Security Advisories](https://www.npmjs.com/advisories)
