/**
 * @fileoverview Tests for authentication hooks
 */

import { renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { SessionProvider } from 'next-auth/react';
import {
  useCurrentUser,
  useRegister,
  useLogin,
  useForgotPassword,
  useResetPassword,
  useVerifyEmail,
} from '@/lib/hooks/use-auth';
import { authApi } from '@/lib/api';
import { useAuthStore } from '@/lib/store';

// Mock the API
jest.mock('@/lib/api', () => ({
  authApi: {
    getCurrentUser: jest.fn(),
    register: jest.fn(),
    login: jest.fn(),
    forgotPassword: jest.fn(),
    resetPassword: jest.fn(),
    verifyEmail: jest.fn(),
  },
}));

// Mock the store
jest.mock('@/lib/store', () => ({
  useAuthStore: jest.fn(() => ({
    setUser: jest.fn(),
    setLoading: jest.fn(),
  })),
}));

// Mock next-auth
jest.mock('next-auth/react', () => ({
  useSession: jest.fn(() => ({
    data: { user: { email: 'test@example.com' } },
    status: 'authenticated',
  })),
  SessionProvider: ({ children }: { children: React.ReactNode }) => children,
}));

const mockAuthApi = authApi as jest.Mocked<typeof authApi>;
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
      <SessionProvider session={null}>
        <QueryClientProvider client={queryClient}>
          {children}
        </QueryClientProvider>
      </SessionProvider>
    );
  };
}

describe('useCurrentUser', () => {
  const mockUser = {
    id: 'user-123',
    email: 'test@example.com',
    full_name: 'Test User',
    organization_id: 'org-123',
  };

  const mockSetUser = jest.fn();
  const mockSetLoading = jest.fn();

  beforeEach(() => {
    jest.clearAllMocks();
    mockUseAuthStore.mockReturnValue({
      setUser: mockSetUser,
      setLoading: mockSetLoading,
      user: null,
      isLoading: true,
      isAuthenticated: false,
      logout: jest.fn(),
    });
  });

  it('should fetch current user when authenticated', async () => {
    mockAuthApi.getCurrentUser.mockResolvedValue(mockUser);

    const { result } = renderHook(() => useCurrentUser(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(mockAuthApi.getCurrentUser).toHaveBeenCalled();
    expect(result.current.data).toEqual(mockUser);
    expect(mockSetUser).toHaveBeenCalledWith(mockUser);
  });

  it('should handle fetch error', async () => {
    mockAuthApi.getCurrentUser.mockRejectedValue(new Error('Unauthorized'));

    const { result } = renderHook(() => useCurrentUser(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => {
      expect(result.current.isError).toBe(true);
    });

    expect(result.current.error).toBeDefined();
  });

  it('should call setLoading when settled', async () => {
    mockAuthApi.getCurrentUser.mockResolvedValue(mockUser);

    renderHook(() => useCurrentUser(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => {
      expect(mockSetLoading).toHaveBeenCalledWith(false);
    });
  });
});

describe('useRegister', () => {
  const mockRegisterData = {
    email: 'new@example.com',
    password: 'SecurePass123',
    full_name: 'New User',
    organization_name: 'New Org',
  };

  const mockResponse = {
    user: { id: 'user-456', email: 'new@example.com' },
    access_token: 'token-123',
  };

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('should register a new user', async () => {
    mockAuthApi.register.mockResolvedValue(mockResponse);

    const { result } = renderHook(() => useRegister(), {
      wrapper: createWrapper(),
    });

    result.current.mutate(mockRegisterData);

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(mockAuthApi.register).toHaveBeenCalledWith(mockRegisterData);
    expect(result.current.data).toEqual(mockResponse);
  });

  it('should handle registration error', async () => {
    mockAuthApi.register.mockRejectedValue(new Error('Email already exists'));

    const { result } = renderHook(() => useRegister(), {
      wrapper: createWrapper(),
    });

    result.current.mutate(mockRegisterData);

    await waitFor(() => {
      expect(result.current.isError).toBe(true);
    });

    expect(result.current.error?.message).toBe('Email already exists');
  });
});

describe('useLogin', () => {
  const mockLoginData = {
    email: 'test@example.com',
    password: 'password123',
  };

  const mockResponse = {
    user: { id: 'user-123', email: 'test@example.com' },
    access_token: 'token-123',
  };

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('should login a user', async () => {
    mockAuthApi.login.mockResolvedValue(mockResponse);

    const { result } = renderHook(() => useLogin(), {
      wrapper: createWrapper(),
    });

    result.current.mutate(mockLoginData);

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(mockAuthApi.login).toHaveBeenCalledWith(mockLoginData);
    expect(result.current.data).toEqual(mockResponse);
  });

  it('should handle login error', async () => {
    mockAuthApi.login.mockRejectedValue(new Error('Invalid credentials'));

    const { result } = renderHook(() => useLogin(), {
      wrapper: createWrapper(),
    });

    result.current.mutate(mockLoginData);

    await waitFor(() => {
      expect(result.current.isError).toBe(true);
    });

    expect(result.current.error?.message).toBe('Invalid credentials');
  });
});

describe('useForgotPassword', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('should send forgot password request', async () => {
    mockAuthApi.forgotPassword.mockResolvedValue({ message: 'Email sent' });

    const { result } = renderHook(() => useForgotPassword(), {
      wrapper: createWrapper(),
    });

    result.current.mutate('test@example.com');

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(mockAuthApi.forgotPassword).toHaveBeenCalledWith('test@example.com');
  });

  it('should handle error for non-existent email', async () => {
    mockAuthApi.forgotPassword.mockRejectedValue(new Error('User not found'));

    const { result } = renderHook(() => useForgotPassword(), {
      wrapper: createWrapper(),
    });

    result.current.mutate('nonexistent@example.com');

    await waitFor(() => {
      expect(result.current.isError).toBe(true);
    });
  });
});

describe('useResetPassword', () => {
  const mockResetData = {
    token: 'reset-token-123',
    password: 'NewSecurePass123',
  };

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('should reset password', async () => {
    mockAuthApi.resetPassword.mockResolvedValue({ message: 'Password reset' });

    const { result } = renderHook(() => useResetPassword(), {
      wrapper: createWrapper(),
    });

    result.current.mutate(mockResetData);

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(mockAuthApi.resetPassword).toHaveBeenCalledWith(
      mockResetData.token,
      mockResetData.password
    );
  });

  it('should handle invalid token error', async () => {
    mockAuthApi.resetPassword.mockRejectedValue(new Error('Invalid or expired token'));

    const { result } = renderHook(() => useResetPassword(), {
      wrapper: createWrapper(),
    });

    result.current.mutate(mockResetData);

    await waitFor(() => {
      expect(result.current.isError).toBe(true);
    });

    expect(result.current.error?.message).toBe('Invalid or expired token');
  });
});

describe('useVerifyEmail', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('should verify email', async () => {
    mockAuthApi.verifyEmail.mockResolvedValue({ message: 'Email verified' });

    const { result } = renderHook(() => useVerifyEmail(), {
      wrapper: createWrapper(),
    });

    result.current.mutate('verify-token-123');

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(mockAuthApi.verifyEmail).toHaveBeenCalledWith('verify-token-123');
  });

  it('should handle verification error', async () => {
    mockAuthApi.verifyEmail.mockRejectedValue(new Error('Token expired'));

    const { result } = renderHook(() => useVerifyEmail(), {
      wrapper: createWrapper(),
    });

    result.current.mutate('expired-token');

    await waitFor(() => {
      expect(result.current.isError).toBe(true);
    });
  });
});
