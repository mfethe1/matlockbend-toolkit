# JiraFlow Frontend

A modern, commercial-style frontend for JiraFlow - AI-powered Jira automation.

## Quick Links

| Resource | Description |
|----------|-------------|
| [Getting Started](#getting-started) | Setup and installation |
| [Development](#development) | Commands and workflows |
| [Architecture](./docs/ARCHITECTURE.md) | Technical design decisions |
| [Contributing](./docs/CONTRIBUTING.md) | How to contribute |
| [Security](./docs/SECURITY.md) | Security practices and guidelines |
| [UX Guidelines](./docs/UX_GUIDELINES.md) | Design and accessibility standards |
| [Accessibility](./docs/ACCESSIBILITY.md) | WCAG compliance and a11y patterns |
| [Reliability](./docs/RELIABILITY.md) | Error handling and resilience patterns |
| [Observability](./docs/OBSERVABILITY.md) | Logging, errors, metrics, analytics |
| [Testing](./docs/TESTING.md) | Test patterns, utilities, coverage |
| [Troubleshooting](./docs/TROUBLESHOOTING.md) | Common issues and solutions |
| [Upgrades](./docs/UPGRADES.md) | Dependency upgrade procedures |
| [Deprecation Policy](./docs/DEPRECATION_POLICY.md) | How we deprecate features |
| [ADRs](./docs/adr/README.md) | Architecture Decision Records |
| [Changelog](./CHANGELOG.md) | Version history |

## Tech Stack

- **Framework**: Next.js 14 (App Router)
- **Styling**: Tailwind CSS + shadcn/ui components
- **State**: Zustand (client state) + React Query (server state)
- **Authentication**: NextAuth.js with SSO providers
- **Payments**: Stripe Elements + Checkout
- **Forms**: React Hook Form + Zod validation
- **Animations**: Framer Motion

## Getting Started

### Prerequisites

- Node.js 18+
- npm or yarn
- Backend API running (see main project README)

### Installation

1. Navigate to the frontend directory:
   ```bash
   cd frontend
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Create environment file:
   ```bash
   cp .env.local.example .env.local
   ```

4. Update `.env.local` with your configuration:
   ```env
   # Backend API URL
   BACKEND_URL=http://localhost:8000

   # NextAuth Configuration (port must match dev server - default 3002)
   NEXTAUTH_URL=http://localhost:3002
   NEXTAUTH_SECRET=your-secret-here

   # OAuth Providers
   GOOGLE_CLIENT_ID=your-google-client-id
   GOOGLE_CLIENT_SECRET=your-google-client-secret
   NEXT_PUBLIC_GOOGLE_ENABLED=true

   MICROSOFT_CLIENT_ID=your-microsoft-client-id
   MICROSOFT_CLIENT_SECRET=your-microsoft-client-secret
   NEXT_PUBLIC_MICROSOFT_ENABLED=true

   # Stripe Configuration
   NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY=pk_test_your_publishable_key
   STRIPE_SECRET_KEY=sk_test_your_secret_key

   # App URL (port must match dev server - default 3002)
   NEXT_PUBLIC_APP_URL=http://localhost:3002
   ```

5. Start the development server:
   ```bash
   npm run dev
   ```

6. Open [http://localhost:3002](http://localhost:3002)

## Project Structure

```
frontend/
├── app/
│   ├── (auth)/                 # Auth pages (login, register)
│   ├── (marketing)/            # Public pages (landing, pricing)
│   ├── (dashboard)/            # Protected dashboard pages
│   └── api/                    # API routes
├── components/
│   ├── ui/                     # shadcn/ui components
│   ├── auth/                   # Auth components
│   ├── pricing/                # Pricing components
│   └── layout/                 # Layout components
├── lib/
│   ├── api.ts                  # API client
│   ├── auth.ts                 # NextAuth config
│   ├── stripe.ts               # Stripe utilities
│   ├── store.ts                # Zustand stores
│   └── utils.ts                # Utility functions
└── public/                     # Static assets
```

## Key Features

### Marketing Pages
- **Landing Page** (`/`): Hero, features, testimonials, CTAs
- **Pricing Page** (`/pricing`): Plan comparison, FAQ
- **Features Page** (`/features`): Detailed feature showcase

### Authentication
- **Login** (`/login`): Email/password + SSO (Google, Microsoft)
- **Register** (`/register`): Multi-step registration wizard
- **Forgot Password** (`/forgot-password`): Password reset flow

### Dashboard
- **Overview** (`/dashboard`): Stats, recent tickets, AI insights
- **Billing** (`/dashboard/billing`): Plan management, invoices
- **Settings** (`/dashboard/settings`): Profile, organization, notifications

## Development

### Commands

```bash
# Development
npm run dev

# Build
npm run build

# Production
npm start

# Type checking
npm run type-check

# Linting
npm run lint
```

### Adding Components

This project uses shadcn/ui. To add new components:

```bash
npx shadcn-ui@latest add [component-name]
```

### API Integration

The API client is located in `lib/api.ts`. All API endpoints are proxied through Next.js rewrites to the backend.

## Deployment

### Vercel (Recommended)

1. Push to GitHub
2. Import project to Vercel
3. Add environment variables
4. Deploy

### Docker

```bash
docker build -t jiraflow-frontend .
docker run -p 3000:3000 jiraflow-frontend
```

## Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `BACKEND_URL` | Backend API URL | Yes |
| `NEXTAUTH_URL` | App URL for NextAuth | Yes |
| `NEXTAUTH_SECRET` | NextAuth encryption secret | Yes |
| `GOOGLE_CLIENT_ID` | Google OAuth client ID | For SSO |
| `GOOGLE_CLIENT_SECRET` | Google OAuth secret | For SSO |
| `MICROSOFT_CLIENT_ID` | Microsoft OAuth client ID | For SSO |
| `MICROSOFT_CLIENT_SECRET` | Microsoft OAuth secret | For SSO |
| `NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY` | Stripe public key | For billing |
| `STRIPE_SECRET_KEY` | Stripe secret key | For billing |

## Testing

### Running Tests

```bash
# Run all tests
npm test

# Run specific test file
npm test -- --testPathPattern="login-form"

# Run with coverage
npm run test:coverage

# Watch mode
npm run test:watch
```

### Test Structure

```
__tests__/
├── components/        # Component unit tests
│   ├── auth/          # Auth component tests
│   ├── billing/       # Billing component tests
│   └── pricing/       # Pricing component tests
├── lib/               # Library/utility tests
├── pages/             # Page integration tests
└── performance/       # Performance & memoization tests
```

### Writing Tests

```tsx
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { LoginForm } from '@/components/auth/login-form';

describe('LoginForm', () => {
  it('submits form with valid data', async () => {
    const user = userEvent.setup();
    render(<LoginForm />);

    await user.type(screen.getByLabelText(/email/i), 'test@example.com');
    await user.type(screen.getByLabelText(/password/i), 'password123');
    await user.click(screen.getByRole('button', { name: /sign in/i }));

    // Assert expected behavior
  });
});
```

## API Client

### Authentication API

```tsx
import { authApi } from '@/lib/api';

// Register a new user
const { user, access_token } = await authApi.register({
  email: 'user@example.com',
  password: 'SecurePass123',
  full_name: 'John Doe',
  organization_name: 'Acme Inc'
});

// Login with credentials
const { user, access_token } = await authApi.login({
  email: 'user@example.com',
  password: 'SecurePass123'
});

// Forgot password
await authApi.forgotPassword('user@example.com');

// Initiate SSO flow
const { url } = await authApi.initSSO('google', callbackUrl);
window.location.href = url;
```

### Billing API

```tsx
import { billingApi } from '@/lib/api';

// Get current subscription
const subscription = await billingApi.getCurrentSubscription();

// Get usage statistics
const usage = await billingApi.getUsage();

// Create checkout session for upgrade
const { url } = await billingApi.createCheckoutSession(
  'price_team_monthly',
  successUrl,
  cancelUrl
);

// Open Stripe billing portal
const { url } = await billingApi.createPortalSession();
```

### Error Handling

```tsx
import { authApi, ApiError } from '@/lib/api';

try {
  await authApi.login({ email, password });
} catch (error) {
  if (error instanceof ApiError) {
    console.log(`Status: ${error.status}`);
    console.log(`Message: ${error.message}`);
    if (error.errors) {
      // Handle validation errors
      Object.entries(error.errors).forEach(([field, messages]) => {
        console.log(`${field}: ${messages.join(', ')}`);
      });
    }
  }
}
```

## React Query Hooks

### Billing Hooks

```tsx
import {
  usePlans,
  useSubscription,
  useUsage,
  useInvoices,
  useCreateCheckoutSession,
  useCreatePortalSession,
  useCancelSubscription,
  useResumeSubscription,
} from '@/lib/hooks';

// Fetch subscription data
const { data: subscription, isLoading, error } = useSubscription();

// Fetch usage statistics
const { data: usage } = useUsage();

// Cancel subscription mutation
const cancelMutation = useCancelSubscription();
await cancelMutation.mutateAsync();
```

## Component Documentation

### Authentication Components

#### LoginForm
Email/password login with SSO options.

```tsx
import { LoginForm } from '@/components/auth/login-form';

<LoginForm />
```

#### RegisterWizard
Multi-step registration with organization setup.

```tsx
import { RegisterWizard } from '@/components/auth/register-wizard';

<RegisterWizard />
```

#### SSOButtons
Social login buttons for Google and Microsoft.

```tsx
import { SSOButtons } from '@/components/auth/sso-buttons';

<SSOButtons callbackUrl="/dashboard" disabled={isLoading} />
```

### Billing Components

#### SubscriptionCard
Displays current subscription with management actions.

```tsx
import { SubscriptionCard } from '@/components/billing/subscription-card';

<SubscriptionCard />
```

#### PlanCard
Individual pricing plan display.

```tsx
import { PlanCard } from '@/components/pricing/plan-card';

<PlanCard
  name="Team"
  description="For scaling organizations"
  price={299}
  interval="month"
  features={[
    { text: '10,000 tickets/month', included: true },
    { text: '25 team members', included: true },
  ]}
  isPopular
  onSelect={() => handleUpgrade('team')}
/>
```

#### PricingToggle
Monthly/yearly billing toggle switch.

```tsx
import { PricingToggle } from '@/components/pricing/pricing-toggle';

const [isYearly, setIsYearly] = useState(false);

<PricingToggle
  isYearly={isYearly}
  onToggle={setIsYearly}
  savings={20}
/>
```

### Layout Components

#### Navbar
Main navigation with authentication state.

```tsx
import { Navbar } from '@/components/layout/navbar';

<Navbar />
```

#### DashboardSidebar
Dashboard navigation sidebar.

```tsx
import { DashboardSidebar } from '@/components/layout/dashboard-sidebar';

const [isOpen, setIsOpen] = useState(false);

<DashboardSidebar
  isOpen={isOpen}
  onClose={() => setIsOpen(false)}
/>
```

## Performance Optimizations

The codebase includes several performance optimizations:

- **React.memo** - Applied to pure presentational components (PlanCard, PricingToggle, etc.)
- **useMemo** - Used for expensive computations (price formatting, etc.)
- **useCallback** - Applied to event handlers to prevent unnecessary re-renders
- **Static data** - Arrays and objects moved outside components when possible
- **React Query** - Configured with appropriate stale times for caching

## Validation Schemas

Form validation uses Zod schemas exported from `lib/api.ts`:

```tsx
import { registerSchema, loginSchema, forgotPasswordSchema } from '@/lib/api';

// Use with react-hook-form
const form = useForm({
  resolver: zodResolver(loginSchema),
});
```

## State Management

### Zustand Store

Global client state is managed with Zustand:

```tsx
import { useBillingStore, useAuthStore } from '@/lib/store';

// Access billing state
const { subscription, plans } = useBillingStore();

// Access auth state
const { user, isAuthenticated } = useAuthStore();
```

## Security

### Security Features

This application implements multiple layers of security:

#### Authentication Security
- **HTTP-only cookies**: Session tokens stored in HTTP-only cookies to prevent XSS attacks
- **CSRF protection**: NextAuth provides built-in CSRF token validation
- **Secure cookie flags**: `Secure`, `SameSite=Lax` in production
- **Session expiration**: Configurable session timeouts with refresh token rotation

#### Input Validation
- **Zod schemas**: All user inputs validated with strict Zod schemas
- **Sanitization**: HTML/script injection prevention on all text inputs
- **File upload validation**: MIME type and size restrictions

#### API Security
- **Rate limiting**: Auth endpoints protected against brute force attacks
- **Request signing**: API requests include HMAC signatures
- **Token refresh**: Automatic token refresh with secure rotation

#### Content Security
- **CSP headers**: Strict Content-Security-Policy configured in `next.config.js`
- **XSS prevention**: React's built-in escaping + additional sanitization
- **HTTPS enforcement**: Automatic redirect to HTTPS in production

### Security Headers

The following headers are configured in production:

```
Content-Security-Policy: default-src 'self'; script-src 'self' 'unsafe-inline' js.stripe.com; ...
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
X-XSS-Protection: 1; mode=block
Referrer-Policy: strict-origin-when-cross-origin
Permissions-Policy: camera=(), microphone=(), geolocation=()
```

### Reporting Vulnerabilities

If you discover a security vulnerability, please:

1. **Do not** open a public issue
2. Email security@jiraflow.com with details
3. Include steps to reproduce
4. Allow 90 days for resolution before disclosure

### Security Checklist for Contributors

Before submitting code:

- [ ] No secrets or API keys in code
- [ ] User inputs validated and sanitized
- [ ] SQL/NoSQL injection prevention verified
- [ ] Authentication required for protected routes
- [ ] Authorization checks for resource access
- [ ] Error messages don't leak sensitive data
- [ ] Dependencies checked for vulnerabilities (`npm audit`)

### Environment Variable Security

| Variable | Exposure | Notes |
|----------|----------|-------|
| `NEXTAUTH_SECRET` | Server only | Never expose to client |
| `STRIPE_SECRET_KEY` | Server only | Never expose to client |
| `NEXT_PUBLIC_*` | Client + Server | Safe for browser |
| `GOOGLE_CLIENT_SECRET` | Server only | Never expose to client |

**Important**: Only variables prefixed with `NEXT_PUBLIC_` are exposed to the browser. All other environment variables remain server-side only.

## License

MIT
