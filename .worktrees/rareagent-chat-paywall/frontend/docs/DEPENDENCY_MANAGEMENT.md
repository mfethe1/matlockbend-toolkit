# Dependency Management

Guidelines for managing npm dependencies in the JiraFlow frontend.

## Table of Contents

- [Dependency Policy](#dependency-policy)
- [Adding Dependencies](#adding-dependencies)
- [Updating Dependencies](#updating-dependencies)
- [Security Audits](#security-audits)
- [Version Pinning](#version-pinning)
- [Approved Packages](#approved-packages)

---

## Dependency Policy

### Evaluation Criteria

Before adding a new dependency, evaluate:

| Criterion | Requirement |
|-----------|-------------|
| **Maintenance** | Active maintenance, updates within 6 months |
| **Downloads** | >10k weekly downloads (exceptions for specialized tools) |
| **Bundle Size** | Justified size increase, tree-shakeable preferred |
| **Security** | No known vulnerabilities, good security track record |
| **License** | MIT, Apache 2.0, or BSD (no GPL for dependencies) |
| **TypeScript** | Has types (built-in or @types package) |

### Decision Tree

```
Need new functionality?
├── Can we use native browser APIs? → Use native
├── Can we use existing dependency? → Use existing
├── Is it a one-time use? → Consider copy-paste
└── Genuinely need package? → Evaluate and add
```

### Size Budget

| Category | Budget |
|----------|--------|
| UI Framework (React, Next.js) | Exempt |
| UI Components (shadcn, Radix) | 100KB gzipped total |
| State Management | 15KB gzipped |
| Form Handling | 20KB gzipped |
| Utilities | 30KB gzipped |
| Dev Dependencies | No limit |

---

## Adding Dependencies

### Process

1. **Open Issue/Discussion**
   - Explain why the dependency is needed
   - List alternatives considered
   - Note bundle size impact

2. **Get Approval**
   - For production deps: Approval from @jiraflow/frontend-leads
   - For dev deps: Approval from any frontend team member

3. **Install with Exact Version**
   ```bash
   npm install package-name@1.2.3 --save-exact
   ```

4. **Update Documentation**
   - Add to approved packages list below
   - Document any setup required
   - Note any gotchas

### Commands

```bash
# Production dependency
npm install package-name --save-exact

# Development dependency
npm install package-name --save-dev --save-exact

# Check bundle impact before installing
npx bundlephobia package-name

# Analyze current bundle
npm run analyze
```

### Peer Dependencies

When a package has peer dependencies:

```bash
# Check peer requirements
npm info package-name peerDependencies

# Install all required peers
npm install package-name peer-dep-1 peer-dep-2
```

---

## Updating Dependencies

### Schedule

| Type | Frequency | Responsibility |
|------|-----------|----------------|
| Security patches | Immediate | Automated + on-call |
| Patch versions | Weekly | Rotating team member |
| Minor versions | Bi-weekly | Rotating team member |
| Major versions | Quarterly | Frontend leads |

### Weekly Update Process

1. **Check for updates**
   ```bash
   npm outdated
   ```

2. **Review changes**
   - Read changelogs for each update
   - Check for breaking changes
   - Review security advisories

3. **Update incrementally**
   ```bash
   # Update one package at a time
   npm update package-name

   # Run tests after each update
   npm test
   ```

4. **Create PR**
   - Title: `chore(deps): weekly dependency updates`
   - List all updated packages with version changes
   - Note any breaking changes or migrations

### Major Version Updates

For major version updates:

1. **Create separate branch**
   ```bash
   git checkout -b deps/upgrade-package-v2
   ```

2. **Read migration guide thoroughly**

3. **Update incrementally**
   - Fix one breaking change at a time
   - Commit after each fix

4. **Full test suite**
   ```bash
   npm run test
   npm run test:e2e
   npm run build
   ```

5. **Create detailed PR**
   - Link to migration guide
   - List all changes made
   - Include before/after bundle sizes

---

## Security Audits

### Automated Scanning

- **Dependabot**: Enabled for security updates
- **npm audit**: Runs on every CI build
- **Snyk**: Weekly deep scans (optional)

### Manual Audit Process

```bash
# Run security audit
npm audit

# Get detailed report
npm audit --json > audit-report.json

# Fix automatically where possible
npm audit fix

# For breaking fixes (review carefully!)
npm audit fix --force
```

### Vulnerability Response

| Severity | Response Time | Action |
|----------|--------------|--------|
| Critical | 24 hours | Immediate patch or remove |
| High | 3 days | Patch in next release |
| Moderate | 2 weeks | Include in regular updates |
| Low | 1 month | Address when convenient |

### When Patch Unavailable

If a vulnerability exists but no patch:

1. Check if vulnerability affects our usage
2. Consider temporary fork with fix
3. Look for alternative package
4. Implement workaround if possible
5. Document risk acceptance if unavoidable

---

## Version Pinning

### Strategy

```json
{
  "dependencies": {
    "react": "18.2.0",          // Exact - framework
    "next": "14.1.0",           // Exact - framework
    "@radix-ui/react-dialog": "1.0.5",  // Exact - UI
    "zod": "3.22.4"             // Exact - validation
  }
}
```

**We use exact versions** for all dependencies to ensure:
- Reproducible builds
- No surprise breaking changes
- Controlled update process

### Lock File

- **Always commit** `package-lock.json`
- **Never delete** lock file to resolve issues
- Use `npm ci` in CI for clean installs

```bash
# Development: allows updates within range
npm install

# CI/Production: exact versions from lock file
npm ci
```

---

## Approved Packages

### Core Framework

| Package | Version | Purpose |
|---------|---------|---------|
| react | 18.2.x | UI library |
| react-dom | 18.2.x | DOM rendering |
| next | 14.x | Framework |
| typescript | 5.x | Type safety |

### UI & Styling

| Package | Version | Purpose |
|---------|---------|---------|
| tailwindcss | 3.4.x | Styling |
| @radix-ui/* | 1.x | Primitives |
| class-variance-authority | 0.7.x | Variant styles |
| clsx | 2.x | Class merging |
| tailwind-merge | 2.x | Tailwind dedup |
| lucide-react | 0.x | Icons |

### State & Data

| Package | Version | Purpose |
|---------|---------|---------|
| zustand | 4.x | Client state |
| @tanstack/react-query | 5.x | Server state |
| zod | 3.x | Validation |

### Auth & Payments

| Package | Version | Purpose |
|---------|---------|---------|
| next-auth | 4.x | Authentication |
| @stripe/stripe-js | 2.x | Stripe frontend |
| @stripe/react-stripe-js | 2.x | Stripe React |

### Development

| Package | Version | Purpose |
|---------|---------|---------|
| jest | 29.x | Unit testing |
| @testing-library/react | 14.x | Component testing |
| playwright | 1.x | E2E testing |
| eslint | 8.x | Linting |
| prettier | 3.x | Formatting |
| storybook | 7.x | Component docs |

### Utilities

| Package | Version | Purpose |
|---------|---------|---------|
| date-fns | 3.x | Date handling |
| nanoid | 5.x | ID generation |

---

## Forbidden Packages

These packages should **not** be used:

| Package | Reason | Alternative |
|---------|--------|-------------|
| moment | Large bundle, deprecated | date-fns |
| lodash (full) | Large bundle | lodash-es or native |
| jquery | Unnecessary with React | Native DOM APIs |
| axios | Fetch is sufficient | Native fetch |
| redux | Overkill for our needs | Zustand |
| styled-components | Bundle size | Tailwind CSS |
| emotion | Bundle size | Tailwind CSS |

---

## Troubleshooting

### Conflicting Peer Dependencies

```bash
# Check what's conflicting
npm ls package-name

# Force resolution (last resort)
# Add to package.json:
{
  "overrides": {
    "package-name": "1.2.3"
  }
}
```

### Lock File Conflicts

```bash
# Regenerate lock file
rm package-lock.json
npm install

# Or resolve conflicts manually
npm install --package-lock-only
```

### Build Failures After Update

1. Clear all caches:
   ```bash
   rm -rf node_modules .next
   npm ci
   ```

2. Check for breaking changes in changelog

3. Verify TypeScript compatibility:
   ```bash
   npm run type-check
   ```

4. Run full test suite:
   ```bash
   npm run test
   ```

---

## Tools

### Bundle Analysis

```bash
# Analyze bundle size
npm run analyze

# Check specific package impact
npx bundlephobia package-name

# Find unused dependencies
npx depcheck
```

### Dependency Visualization

```bash
# View dependency tree
npm ls --all

# Find why a package is installed
npm why package-name

# Check for duplicates
npm dedupe --dry-run
```

---

## References

- [npm Documentation](https://docs.npmjs.com/)
- [Semantic Versioning](https://semver.org/)
- [Bundlephobia](https://bundlephobia.com/)
- [Snyk Vulnerability Database](https://snyk.io/vuln/)
