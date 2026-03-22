import { useAuthStore, useBillingStore, useUIStore } from '@/lib/store';
import { act } from '@testing-library/react';

// Reset stores between tests
beforeEach(() => {
  useAuthStore.setState({
    user: null,
    organization: null,
    isAuthenticated: false,
    isLoading: true,
  });
  useBillingStore.setState({
    plans: [],
    currentPlan: null,
    subscription: null,
    usage: null,
    billingInterval: 'monthly',
  });
  useUIStore.setState({
    sidebarOpen: true,
    mobileMenuOpen: false,
    theme: 'system',
  });
});

describe('useAuthStore', () => {
  it('has correct initial state', () => {
    const state = useAuthStore.getState();

    expect(state.user).toBeNull();
    expect(state.organization).toBeNull();
    expect(state.isAuthenticated).toBe(false);
    expect(state.isLoading).toBe(true);
  });

  it('setUser updates user and isAuthenticated', () => {
    const mockUser = {
      id: '1',
      email: 'test@example.com',
      full_name: 'Test User',
      is_active: true,
      is_verified: true,
      created_at: '2024-01-01',
    };

    act(() => {
      useAuthStore.getState().setUser(mockUser);
    });

    const state = useAuthStore.getState();
    expect(state.user).toEqual(mockUser);
    expect(state.isAuthenticated).toBe(true);
  });

  it('setUser with null sets isAuthenticated to false', () => {
    act(() => {
      useAuthStore.getState().setUser(null);
    });

    const state = useAuthStore.getState();
    expect(state.user).toBeNull();
    expect(state.isAuthenticated).toBe(false);
  });

  it('setOrganization updates organization', () => {
    const mockOrg = {
      id: '1',
      name: 'Test Org',
      slug: 'test-org',
      plan: 'team',
      created_at: '2024-01-01',
    };

    act(() => {
      useAuthStore.getState().setOrganization(mockOrg);
    });

    expect(useAuthStore.getState().organization).toEqual(mockOrg);
  });

  it('setLoading updates isLoading', () => {
    act(() => {
      useAuthStore.getState().setLoading(false);
    });

    expect(useAuthStore.getState().isLoading).toBe(false);
  });

  it('logout clears user and organization', () => {
    // First set some data
    act(() => {
      useAuthStore.getState().setUser({
        id: '1',
        email: 'test@example.com',
        full_name: 'Test',
        is_active: true,
        is_verified: true,
        created_at: '2024-01-01',
      });
      useAuthStore.getState().setOrganization({
        id: '1',
        name: 'Test',
        slug: 'test',
        plan: 'free',
        created_at: '2024-01-01',
      });
    });

    // Then logout
    act(() => {
      useAuthStore.getState().logout();
    });

    const state = useAuthStore.getState();
    expect(state.user).toBeNull();
    expect(state.organization).toBeNull();
    expect(state.isAuthenticated).toBe(false);
  });
});

describe('useBillingStore', () => {
  it('has correct initial state', () => {
    const state = useBillingStore.getState();

    expect(state.plans).toEqual([]);
    expect(state.currentPlan).toBeNull();
    expect(state.subscription).toBeNull();
    expect(state.usage).toBeNull();
    expect(state.billingInterval).toBe('monthly');
  });

  it('setPlans updates plans', () => {
    const mockPlans = [
      { id: '1', name: 'Free', price_monthly: 0 },
      { id: '2', name: 'Pro', price_monthly: 99 },
    ];

    act(() => {
      useBillingStore.getState().setPlans(mockPlans as any);
    });

    expect(useBillingStore.getState().plans).toEqual(mockPlans);
  });

  it('setSubscription updates subscription', () => {
    const mockSub = {
      id: 'sub_1',
      plan_id: '1',
      plan_name: 'Team',
      status: 'active' as const,
      current_period_start: '2024-01-01',
      current_period_end: '2024-02-01',
      cancel_at_period_end: false,
    };

    act(() => {
      useBillingStore.getState().setSubscription(mockSub);
    });

    expect(useBillingStore.getState().subscription).toEqual(mockSub);
  });

  it('setUsage updates usage', () => {
    const mockUsage = {
      tickets_this_month: 500,
      tickets_limit: 1000,
      repositories_count: 3,
      repositories_limit: 5,
      team_members_count: 5,
      team_members_limit: 10,
      period_start: '2024-01-01',
      period_end: '2024-02-01',
    };

    act(() => {
      useBillingStore.getState().setUsage(mockUsage);
    });

    expect(useBillingStore.getState().usage).toEqual(mockUsage);
  });

  it('setBillingInterval updates interval', () => {
    act(() => {
      useBillingStore.getState().setBillingInterval('yearly');
    });

    expect(useBillingStore.getState().billingInterval).toBe('yearly');
  });
});

describe('useUIStore', () => {
  it('has correct initial state', () => {
    const state = useUIStore.getState();

    expect(state.sidebarOpen).toBe(true);
    expect(state.mobileMenuOpen).toBe(false);
    expect(state.theme).toBe('system');
  });

  it('toggleSidebar toggles sidebarOpen', () => {
    act(() => {
      useUIStore.getState().toggleSidebar();
    });

    expect(useUIStore.getState().sidebarOpen).toBe(false);

    act(() => {
      useUIStore.getState().toggleSidebar();
    });

    expect(useUIStore.getState().sidebarOpen).toBe(true);
  });

  it('toggleMobileMenu toggles mobileMenuOpen', () => {
    act(() => {
      useUIStore.getState().toggleMobileMenu();
    });

    expect(useUIStore.getState().mobileMenuOpen).toBe(true);

    act(() => {
      useUIStore.getState().toggleMobileMenu();
    });

    expect(useUIStore.getState().mobileMenuOpen).toBe(false);
  });

  it('setTheme updates theme', () => {
    act(() => {
      useUIStore.getState().setTheme('dark');
    });

    expect(useUIStore.getState().theme).toBe('dark');

    act(() => {
      useUIStore.getState().setTheme('light');
    });

    expect(useUIStore.getState().theme).toBe('light');
  });
});
