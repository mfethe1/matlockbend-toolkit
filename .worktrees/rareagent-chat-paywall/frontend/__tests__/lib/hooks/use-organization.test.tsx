/**
 * @fileoverview Tests for organization hooks
 */

import { renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import {
  useOrganization,
  useUpdateOrganization,
  useOrganizationMembers,
  useInviteMember,
  useRemoveMember,
  useUpdateMemberRole,
} from '@/lib/hooks/use-organization';
import { organizationsApi } from '@/lib/api';
import { useAuthStore } from '@/lib/store';

// Mock the API
jest.mock('@/lib/api', () => ({
  organizationsApi: {
    getCurrent: jest.fn(),
    update: jest.fn(),
    getMembers: jest.fn(),
    inviteMember: jest.fn(),
    removeMember: jest.fn(),
    updateMemberRole: jest.fn(),
  },
}));

// Mock the store
jest.mock('@/lib/store', () => ({
  useAuthStore: jest.fn(() => ({
    setOrganization: jest.fn(),
  })),
}));

const mockOrganizationsApi = organizationsApi as jest.Mocked<typeof organizationsApi>;
const mockUseAuthStore = useAuthStore as jest.MockedFunction<typeof useAuthStore>;

// Test wrapper with QueryClient
function createWrapper() {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
        gcTime: 0,
      },
      mutations: {
        retry: false,
      },
    },
  });

  return function Wrapper({ children }: { children: React.ReactNode }) {
    return (
      <QueryClientProvider client={queryClient}>
        {children}
      </QueryClientProvider>
    );
  };
}

describe('useOrganization', () => {
  const mockOrganization = {
    id: 'org-123',
    name: 'Test Organization',
    slug: 'test-org',
    plan: 'team',
    created_at: '2024-01-01T00:00:00Z',
  };

  const mockSetOrganization = jest.fn();

  beforeEach(() => {
    jest.clearAllMocks();
    mockUseAuthStore.mockReturnValue({
      setOrganization: mockSetOrganization,
      organization: null,
      user: null,
      isLoading: false,
      isAuthenticated: false,
      setUser: jest.fn(),
      setLoading: jest.fn(),
      logout: jest.fn(),
    });
  });

  it('should fetch current organization', async () => {
    mockOrganizationsApi.getCurrent.mockResolvedValue(mockOrganization);

    const { result } = renderHook(() => useOrganization(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(mockOrganizationsApi.getCurrent).toHaveBeenCalled();
    expect(result.current.data).toEqual(mockOrganization);
    expect(mockSetOrganization).toHaveBeenCalledWith(mockOrganization);
  });

  it('should handle fetch error', async () => {
    mockOrganizationsApi.getCurrent.mockRejectedValue(new Error('Not found'));

    const { result } = renderHook(() => useOrganization(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => {
      expect(result.current.isError).toBe(true);
    });

    expect(result.current.error?.message).toBe('Not found');
  });
});

describe('useUpdateOrganization', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    mockUseAuthStore.mockReturnValue({
      setOrganization: jest.fn(),
      organization: null,
      user: null,
      isLoading: false,
      isAuthenticated: false,
      setUser: jest.fn(),
      setLoading: jest.fn(),
      logout: jest.fn(),
    });
  });

  it('should update organization', async () => {
    const updatedOrg = { id: 'org-123', name: 'Updated Org' };
    mockOrganizationsApi.update.mockResolvedValue(updatedOrg);

    const { result } = renderHook(() => useUpdateOrganization(), {
      wrapper: createWrapper(),
    });

    result.current.mutate({ name: 'Updated Org' });

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(mockOrganizationsApi.update).toHaveBeenCalledWith({ name: 'Updated Org' });
  });

  it('should handle update error', async () => {
    mockOrganizationsApi.update.mockRejectedValue(new Error('Update failed'));

    const { result } = renderHook(() => useUpdateOrganization(), {
      wrapper: createWrapper(),
    });

    result.current.mutate({ name: 'Test' });

    await waitFor(() => {
      expect(result.current.isError).toBe(true);
    });

    expect(result.current.error?.message).toBe('Update failed');
  });
});

describe('useOrganizationMembers', () => {
  const mockMembers = [
    { id: 'member-1', email: 'user1@example.com', role: 'admin' },
    { id: 'member-2', email: 'user2@example.com', role: 'member' },
  ];

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('should fetch organization members', async () => {
    mockOrganizationsApi.getMembers.mockResolvedValue(mockMembers);

    const { result } = renderHook(() => useOrganizationMembers(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(mockOrganizationsApi.getMembers).toHaveBeenCalled();
    expect(result.current.data).toEqual(mockMembers);
  });

  it('should handle fetch error', async () => {
    mockOrganizationsApi.getMembers.mockRejectedValue(new Error('Forbidden'));

    const { result } = renderHook(() => useOrganizationMembers(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => {
      expect(result.current.isError).toBe(true);
    });
  });
});

describe('useInviteMember', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('should invite a member', async () => {
    mockOrganizationsApi.inviteMember.mockResolvedValue({
      id: 'invite-123',
      email: 'newuser@example.com',
      role: 'member',
    });

    const { result } = renderHook(() => useInviteMember(), {
      wrapper: createWrapper(),
    });

    result.current.mutate({ email: 'newuser@example.com', role: 'member' });

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(mockOrganizationsApi.inviteMember).toHaveBeenCalledWith(
      'newuser@example.com',
      'member'
    );
  });

  it('should handle invite error', async () => {
    mockOrganizationsApi.inviteMember.mockRejectedValue(
      new Error('User already exists')
    );

    const { result } = renderHook(() => useInviteMember(), {
      wrapper: createWrapper(),
    });

    result.current.mutate({ email: 'existing@example.com', role: 'member' });

    await waitFor(() => {
      expect(result.current.isError).toBe(true);
    });

    expect(result.current.error?.message).toBe('User already exists');
  });
});

describe('useRemoveMember', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('should remove a member', async () => {
    mockOrganizationsApi.removeMember.mockResolvedValue({ success: true });

    const { result } = renderHook(() => useRemoveMember(), {
      wrapper: createWrapper(),
    });

    result.current.mutate('member-123');

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(mockOrganizationsApi.removeMember).toHaveBeenCalledWith('member-123');
  });

  it('should handle remove error', async () => {
    mockOrganizationsApi.removeMember.mockRejectedValue(
      new Error('Cannot remove owner')
    );

    const { result } = renderHook(() => useRemoveMember(), {
      wrapper: createWrapper(),
    });

    result.current.mutate('owner-123');

    await waitFor(() => {
      expect(result.current.isError).toBe(true);
    });

    expect(result.current.error?.message).toBe('Cannot remove owner');
  });
});

describe('useUpdateMemberRole', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('should update member role', async () => {
    mockOrganizationsApi.updateMemberRole.mockResolvedValue({
      id: 'member-123',
      role: 'admin',
    });

    const { result } = renderHook(() => useUpdateMemberRole(), {
      wrapper: createWrapper(),
    });

    result.current.mutate({ memberId: 'member-123', role: 'admin' });

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(mockOrganizationsApi.updateMemberRole).toHaveBeenCalledWith(
      'member-123',
      'admin'
    );
  });

  it('should handle role update error', async () => {
    mockOrganizationsApi.updateMemberRole.mockRejectedValue(
      new Error('Insufficient permissions')
    );

    const { result } = renderHook(() => useUpdateMemberRole(), {
      wrapper: createWrapper(),
    });

    result.current.mutate({ memberId: 'member-123', role: 'owner' });

    await waitFor(() => {
      expect(result.current.isError).toBe(true);
    });

    expect(result.current.error?.message).toBe('Insufficient permissions');
  });
});
