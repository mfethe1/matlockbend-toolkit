# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial frontend implementation with Next.js 14 App Router
- Authentication system with NextAuth.js (email/password + SSO)
- Marketing pages (landing, pricing, features)
- Billing dashboard with Stripe integration
- Component library based on shadcn/ui
- Comprehensive test suite (unit, integration, E2E)
- CI/CD pipeline with GitHub Actions
- Storybook for component documentation
- Performance monitoring and budgets

### Security
- Input validation and sanitization utilities
- Rate limiting for authentication endpoints
- CSRF protection via NextAuth
- Secure cookie configuration

## Versioning Guide

### Version Format

We use Semantic Versioning: `MAJOR.MINOR.PATCH`

- **MAJOR**: Breaking changes that require user action
- **MINOR**: New features, backwards compatible
- **PATCH**: Bug fixes, backwards compatible

### Pre-release Versions

- `1.0.0-alpha.1` - Early development, unstable
- `1.0.0-beta.1` - Feature complete, testing phase
- `1.0.0-rc.1` - Release candidate, final testing

### When to Bump Versions

#### MAJOR (1.0.0 -> 2.0.0)
- Removing or renaming public API endpoints
- Changing authentication flow
- Breaking changes to component props
- Removing deprecated features
- Major UI redesign affecting user workflows

#### MINOR (1.0.0 -> 1.1.0)
- New pages or features
- New components
- New API integrations
- Performance improvements
- New optional props on components

#### PATCH (1.0.0 -> 1.0.1)
- Bug fixes
- Security patches
- Documentation updates
- Dependency updates (non-breaking)
- Style/CSS fixes

### Release Process

1. **Create Release Branch**
   ```bash
   git checkout -b release/v1.2.0
   ```

2. **Update CHANGELOG**
   - Move "Unreleased" items to new version section
   - Add release date
   - Review and clean up entries

3. **Update Version**
   ```bash
   npm version minor  # or major/patch
   ```

4. **Create Pull Request**
   - Title: `Release v1.2.0`
   - Include changelog summary
   - Get approval from frontend leads

5. **Merge and Tag**
   ```bash
   git tag -a v1.2.0 -m "Release v1.2.0"
   git push origin v1.2.0
   ```

6. **Create GitHub Release**
   - Use tag `v1.2.0`
   - Copy changelog section as release notes
   - Attach any migration guides if needed

### Changelog Entry Guidelines

#### Good Entry
```markdown
### Added
- User can now export billing invoices as PDF (#123)

### Fixed
- Login button no longer disabled after failed SSO attempt (#456)

### Changed
- Pricing page now shows annual savings more prominently

### Security
- Upgraded next-auth to 4.24.5 to fix session vulnerability (CVE-2024-1234)
```

#### Bad Entry
```markdown
### Changed
- Fixed stuff
- Updated dependencies
- Various improvements
```

### Categories

Use these categories in order:

1. **Added** - New features
2. **Changed** - Changes to existing functionality
3. **Deprecated** - Features to be removed in future
4. **Removed** - Features removed in this release
5. **Fixed** - Bug fixes
6. **Security** - Security-related changes

### Linking Issues

Always reference issue/PR numbers:
```markdown
- Add dark mode toggle ([#123](https://github.com/org/repo/issues/123))
```

### Migration Notes

For breaking changes, add migration section:
```markdown
## [2.0.0] - 2024-03-15

### Breaking Changes

#### Authentication API Changed

**Before:**
```typescript
const user = await auth.login(email, password);
```

**After:**
```typescript
const { user, token } = await auth.signIn({ email, password });
```

**Migration:**
1. Update all `auth.login()` calls to `auth.signIn()`
2. Handle the new return type with destructuring
3. Store token if needed for API calls
```

---

## Template for New Releases

```markdown
## [X.Y.Z] - YYYY-MM-DD

### Added
- Feature description (#issue)

### Changed
- Change description (#issue)

### Deprecated
- Deprecated feature and timeline

### Removed
- Removed feature (#issue)

### Fixed
- Bug fix description (#issue)

### Security
- Security fix description (CVE if applicable)
```

[Unreleased]: https://github.com/jiraflow/frontend/compare/v1.0.0...HEAD
