/**
 * @fileoverview Mock Data Factories
 *
 * Provides factory functions for generating consistent test data.
 * Use these to create mock objects for unit and integration tests.
 *
 * @module __tests__/utils/mock-factories
 *
 * @example
 * import { createMockUser, createMockOrganization } from '@/__tests__/utils/mock-factories';
 *
 * const user = createMockUser({ email: 'custom@example.com' });
 * const org = createMockOrganization({ plan: 'team' });
 */

import type {
  User,
  Organization,
  OrganizationMember,
  Plan,
  Subscription,
  UsageStats,
  Invoice,
  AuthResponse,
} from '@/lib/api';

/**
 * Counter for generating unique IDs
 */
let idCounter = 0;

/**
 * Generate a unique ID
 */
export function generateId(prefix = 'id'): string {
  idCounter++;
  return `${prefix}_${idCounter}_${Date.now()}`;
}

/**
 * Reset ID counter (useful between tests)
 */
export function resetIdCounter(): void {
  idCounter = 0;
}

/**
 * Create a mock user
 */
export function createMockUser(overrides: Partial<User> = {}): User {
  const id = overrides.id || generateId('user');
  return {
    id,
    email: `user-${id}@example.com`,
    full_name: `Test User ${id}`,
    avatar_url: undefined,
    is_active: true,
    is_verified: true,
    created_at: new Date().toISOString(),
    organization_id: generateId('org'),
    ...overrides,
  };
}

/**
 * Create a mock organization
 */
export function createMockOrganization(overrides: Partial<Organization> = {}): Organization {
  const id = overrides.id || generateId('org');
  return {
    id,
    name: `Test Organization ${id}`,
    slug: `test-org-${id}`,
    plan: 'starter',
    created_at: new Date().toISOString(),
    ...overrides,
  };
}

/**
 * Create a mock organization member
 */
export function createMockOrganizationMember(
  overrides: Partial<OrganizationMember> = {}
): OrganizationMember {
  const id = overrides.id || generateId('member');
  return {
    id,
    user_id: generateId('user'),
    email: `member-${id}@example.com`,
    full_name: `Team Member ${id}`,
    role: 'member',
    joined_at: new Date().toISOString(),
    ...overrides,
  };
}

/**
 * Create a mock plan
 */
export function createMockPlan(overrides: Partial<Plan> = {}): Plan {
  const id = overrides.id || 'starter';
  return {
    id,
    name: id.charAt(0).toUpperCase() + id.slice(1),
    description: `${id} plan description`,
    price_monthly: 99,
    price_yearly: 990,
    stripe_price_id_monthly: `price_${id}_monthly`,
    stripe_price_id_yearly: `price_${id}_yearly`,
    features: ['Feature 1', 'Feature 2', 'Feature 3'],
    limits: {
      tickets_per_month: 100,
      repositories: 5,
      team_members: 10,
      integrations: 3,
    },
    is_popular: id === 'team',
    ...overrides,
  };
}

/**
 * Create mock plans for all tiers
 */
export function createMockPlans(): Plan[] {
  return [
    createMockPlan({
      id: 'free',
      name: 'Free',
      price_monthly: 0,
      price_yearly: 0,
      limits: {
        tickets_per_month: 10,
        repositories: 1,
        team_members: 1,
        integrations: 1,
      },
    }),
    createMockPlan({
      id: 'starter',
      name: 'Starter',
      price_monthly: 99,
      price_yearly: 990,
    }),
    createMockPlan({
      id: 'team',
      name: 'Team',
      price_monthly: 299,
      price_yearly: 2990,
      is_popular: true,
      limits: {
        tickets_per_month: 1000,
        repositories: 20,
        team_members: 50,
        integrations: 10,
      },
    }),
    createMockPlan({
      id: 'enterprise',
      name: 'Enterprise',
      price_monthly: 999,
      price_yearly: 9990,
      limits: {
        tickets_per_month: -1, // Unlimited
        repositories: -1,
        team_members: -1,
        integrations: -1,
      },
    }),
  ];
}

/**
 * Create a mock subscription
 */
export function createMockSubscription(overrides: Partial<Subscription> = {}): Subscription {
  const now = new Date();
  const periodEnd = new Date(now);
  periodEnd.setMonth(periodEnd.getMonth() + 1);

  return {
    id: generateId('sub'),
    plan_id: 'starter',
    plan_name: 'Starter',
    status: 'active',
    current_period_start: now.toISOString(),
    current_period_end: periodEnd.toISOString(),
    cancel_at_period_end: false,
    trial_end: undefined,
    ...overrides,
  };
}

/**
 * Create a mock subscription in trial
 */
export function createMockTrialSubscription(overrides: Partial<Subscription> = {}): Subscription {
  const trialEnd = new Date();
  trialEnd.setDate(trialEnd.getDate() + 14);

  return createMockSubscription({
    status: 'trialing',
    trial_end: trialEnd.toISOString(),
    ...overrides,
  });
}

/**
 * Create mock usage stats
 */
export function createMockUsageStats(overrides: Partial<UsageStats> = {}): UsageStats {
  const now = new Date();
  const periodStart = new Date(now.getFullYear(), now.getMonth(), 1);
  const periodEnd = new Date(now.getFullYear(), now.getMonth() + 1, 0);

  return {
    tickets_this_month: 45,
    tickets_limit: 100,
    repositories_count: 3,
    repositories_limit: 5,
    team_members_count: 5,
    team_members_limit: 10,
    period_start: periodStart.toISOString(),
    period_end: periodEnd.toISOString(),
    ...overrides,
  };
}

/**
 * Create a mock invoice
 */
export function createMockInvoice(overrides: Partial<Invoice> = {}): Invoice {
  const id = overrides.id || generateId('inv');
  return {
    id,
    number: `INV-${id}`,
    amount: 9900, // $99.00 in cents
    currency: 'usd',
    status: 'paid',
    created_at: new Date().toISOString(),
    pdf_url: `https://stripe.com/invoices/${id}.pdf`,
    ...overrides,
  };
}

/**
 * Create mock invoices
 */
export function createMockInvoices(count = 3): Invoice[] {
  return Array.from({ length: count }, (_, i) => {
    const date = new Date();
    date.setMonth(date.getMonth() - i);
    return createMockInvoice({
      created_at: date.toISOString(),
      status: i === 0 ? 'paid' : 'paid',
    });
  });
}

/**
 * Create a mock auth response
 */
export function createMockAuthResponse(overrides: Partial<AuthResponse> = {}): AuthResponse {
  return {
    access_token: `token_${generateId('auth')}`,
    token_type: 'bearer',
    user: createMockUser(),
    ...overrides,
  };
}

/**
 * Create a mock API error response
 */
export function createMockApiError(
  status: number,
  message: string,
  errors?: Record<string, string[]>
): { status: number; message: string; errors?: Record<string, string[]> } {
  return {
    status,
    message,
    errors,
  };
}

/**
 * Create mock validation errors
 */
export function createMockValidationErrors(
  fields: Record<string, string>
): Record<string, string[]> {
  return Object.fromEntries(
    Object.entries(fields).map(([key, message]) => [key, [message]])
  );
}

/**
 * Create a mock Stripe checkout session
 */
export function createMockCheckoutSession(): { sessionId: string; url: string } {
  const sessionId = `cs_test_${generateId('session')}`;
  return {
    sessionId,
    url: `https://checkout.stripe.com/c/pay/${sessionId}`,
  };
}

/**
 * Create a mock Stripe portal session
 */
export function createMockPortalSession(): { url: string } {
  return {
    url: `https://billing.stripe.com/p/session/${generateId('portal')}`,
  };
}

/**
 * Create a mock SSO init response
 */
export function createMockSSOInitResponse(provider: string): { url: string } {
  return {
    url: `https://accounts.${provider}.com/oauth?state=${generateId('state')}`,
  };
}

/**
 * Create mock form data for registration
 */
export function createMockRegistrationData() {
  const id = generateId('reg');
  return {
    email: `newuser-${id}@example.com`,
    password: 'SecurePass123!',
    full_name: `New User ${id}`,
    organization_name: `New Org ${id}`,
    team_size: '2-10',
  };
}

/**
 * Create mock form data for login
 */
export function createMockLoginData() {
  return {
    email: 'user@example.com',
    password: 'SecurePass123!',
  };
}
