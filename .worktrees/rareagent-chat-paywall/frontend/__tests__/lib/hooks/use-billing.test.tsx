import { renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { usePlans, useSubscription, useUsage, useInvoices } from '@/lib/hooks/use-billing';
import { billingApi } from '@/lib/api';
import { ReactNode } from 'react';

// Mock the API
jest.mock('@/lib/api', () => ({
  billingApi: {
    getPlans: jest.fn(),
    getCurrentSubscription: jest.fn(),
    getUsage: jest.fn(),
    getInvoices: jest.fn(),
    createCheckoutSession: jest.fn(),
    createPortalSession: jest.fn(),
    cancelSubscription: jest.fn(),
    resumeSubscription: jest.fn(),
  },
}));

// Mock the store
jest.mock('@/lib/store', () => ({
  useBillingStore: () => ({
    setPlans: jest.fn(),
    setSubscription: jest.fn(),
    setUsage: jest.fn(),
  }),
}));

const createWrapper = () => {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
    },
  });
  return ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
};

describe('usePlans', () => {
  it('fetches plans successfully', async () => {
    const mockPlans = [
      { id: '1', name: 'Free', price_monthly: 0 },
      { id: '2', name: 'Starter', price_monthly: 99 },
    ];
    (billingApi.getPlans as jest.Mock).mockResolvedValue(mockPlans);

    const { result } = renderHook(() => usePlans(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(result.current.data).toEqual(mockPlans);
    expect(billingApi.getPlans).toHaveBeenCalled();
  });

  it('handles error', async () => {
    (billingApi.getPlans as jest.Mock).mockRejectedValue(new Error('Failed'));

    const { result } = renderHook(() => usePlans(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => {
      expect(result.current.isError).toBe(true);
    });
  });
});

describe('useSubscription', () => {
  it('fetches subscription successfully', async () => {
    const mockSubscription = {
      id: 'sub_1',
      plan_name: 'Team',
      status: 'active',
    };
    (billingApi.getCurrentSubscription as jest.Mock).mockResolvedValue(mockSubscription);

    const { result } = renderHook(() => useSubscription(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(result.current.data).toEqual(mockSubscription);
  });
});

describe('useUsage', () => {
  it('fetches usage successfully', async () => {
    const mockUsage = {
      tickets_this_month: 500,
      tickets_limit: 1000,
      repositories_count: 3,
      repositories_limit: 5,
    };
    (billingApi.getUsage as jest.Mock).mockResolvedValue(mockUsage);

    const { result } = renderHook(() => useUsage(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(result.current.data).toEqual(mockUsage);
  });
});

describe('useInvoices', () => {
  it('fetches invoices successfully', async () => {
    const mockInvoices = [
      { id: 'inv_1', amount: 299, status: 'paid' },
      { id: 'inv_2', amount: 299, status: 'paid' },
    ];
    (billingApi.getInvoices as jest.Mock).mockResolvedValue(mockInvoices);

    const { result } = renderHook(() => useInvoices(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(result.current.data).toEqual(mockInvoices);
  });
});
