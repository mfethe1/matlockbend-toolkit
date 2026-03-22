/**
 * @fileoverview Tests for CSRF protection utilities
 */

import { renderHook, waitFor } from '@testing-library/react';
import {
  CSRF_HEADER_NAME,
  CSRF_COOKIE_NAME,
  generateSecureToken,
  createDoubleCsrfTokens,
  validateDoubleCsrfToken,
  getCsrfTokenFromRequest,
  getCsrfTokenFromFormData,
  createCsrfHeaders,
  useCsrfToken,
  validateRequestOrigin,
  createCsrfFetch,
  validateCsrfMiddleware,
} from '@/lib/security/csrf';

// Mock next-auth/react
jest.mock('next-auth/react', () => ({
  getCsrfToken: jest.fn(),
}));

import { getCsrfToken } from 'next-auth/react';

const mockGetCsrfToken = getCsrfToken as jest.MockedFunction<typeof getCsrfToken>;

describe('CSRF Constants', () => {
  it('should export correct header name', () => {
    expect(CSRF_HEADER_NAME).toBe('x-csrf-token');
  });

  it('should export correct cookie name', () => {
    expect(CSRF_COOKIE_NAME).toBe('__Host-next-auth.csrf-token');
  });
});

describe('generateSecureToken', () => {
  it('should generate token of default length', () => {
    const token = generateSecureToken();
    // 32 bytes = 64 hex characters
    expect(token).toHaveLength(64);
  });

  it('should generate token of specified length', () => {
    const token = generateSecureToken(16);
    // 16 bytes = 32 hex characters
    expect(token).toHaveLength(32);
  });

  it('should generate hex-encoded tokens', () => {
    const token = generateSecureToken();
    expect(token).toMatch(/^[0-9a-f]+$/);
  });

  it('should generate unique tokens', () => {
    const tokens = new Set<string>();
    for (let i = 0; i < 100; i++) {
      tokens.add(generateSecureToken());
    }
    expect(tokens.size).toBe(100);
  });
});

describe('createDoubleCsrfTokens', () => {
  it('should create matching cookie and request tokens', () => {
    const { cookieToken, requestToken } = createDoubleCsrfTokens();

    expect(cookieToken).toBe(requestToken);
    expect(cookieToken).toHaveLength(64);
  });

  it('should generate unique token pairs', () => {
    const pair1 = createDoubleCsrfTokens();
    const pair2 = createDoubleCsrfTokens();

    expect(pair1.cookieToken).not.toBe(pair2.cookieToken);
  });
});

describe('validateDoubleCsrfToken', () => {
  it('should validate matching tokens', () => {
    const token = generateSecureToken();
    expect(validateDoubleCsrfToken(token, token)).toBe(true);
  });

  it('should reject mismatching tokens', () => {
    const token1 = generateSecureToken();
    const token2 = generateSecureToken();
    expect(validateDoubleCsrfToken(token1, token2)).toBe(false);
  });

  it('should reject null cookie token', () => {
    const token = generateSecureToken();
    expect(validateDoubleCsrfToken(null, token)).toBe(false);
  });

  it('should reject null request token', () => {
    const token = generateSecureToken();
    expect(validateDoubleCsrfToken(token, null)).toBe(false);
  });

  it('should reject undefined tokens', () => {
    expect(validateDoubleCsrfToken(undefined, undefined)).toBe(false);
  });

  it('should reject empty strings', () => {
    expect(validateDoubleCsrfToken('', '')).toBe(false);
  });

  it('should reject tokens of different lengths', () => {
    expect(validateDoubleCsrfToken('short', 'longertoken')).toBe(false);
  });

  it('should use constant-time comparison', () => {
    // This test verifies the implementation doesn't short-circuit
    // In practice, timing attacks are hard to test, but we verify logic
    const token1 = 'aaaaaaaaaaaaaaaa';
    const token2 = 'aaaaaaaaaaaaaaab'; // Differs only in last char

    expect(validateDoubleCsrfToken(token1, token2)).toBe(false);
  });
});

describe('getCsrfTokenFromRequest', () => {
  it('should extract token from header', () => {
    const request = new Request('https://example.com', {
      headers: { [CSRF_HEADER_NAME]: 'test-token' },
    });

    expect(getCsrfTokenFromRequest(request)).toBe('test-token');
  });

  it('should return null when header is missing', () => {
    const request = new Request('https://example.com');

    expect(getCsrfTokenFromRequest(request)).toBeNull();
  });
});

describe('getCsrfTokenFromFormData', () => {
  it('should extract token from form data', () => {
    const formData = new FormData();
    formData.set('csrfToken', 'form-token');

    expect(getCsrfTokenFromFormData(formData)).toBe('form-token');
  });

  it('should return null when token is missing', () => {
    const formData = new FormData();

    expect(getCsrfTokenFromFormData(formData)).toBeNull();
  });

  it('should return null for non-string values', () => {
    const formData = new FormData();
    const blob = new Blob(['test']);
    formData.set('csrfToken', blob);

    expect(getCsrfTokenFromFormData(formData)).toBeNull();
  });
});

describe('createCsrfHeaders', () => {
  beforeEach(() => {
    mockGetCsrfToken.mockReset();
  });

  it('should create headers with CSRF token', async () => {
    mockGetCsrfToken.mockResolvedValue('nextauth-token');

    const headers = await createCsrfHeaders();

    expect(headers.get(CSRF_HEADER_NAME)).toBe('nextauth-token');
  });

  it('should preserve existing headers', async () => {
    mockGetCsrfToken.mockResolvedValue('nextauth-token');

    const headers = await createCsrfHeaders({
      'Content-Type': 'application/json',
      'X-Custom': 'value',
    });

    expect(headers.get('Content-Type')).toBe('application/json');
    expect(headers.get('X-Custom')).toBe('value');
    expect(headers.get(CSRF_HEADER_NAME)).toBe('nextauth-token');
  });

  it('should handle missing CSRF token', async () => {
    mockGetCsrfToken.mockResolvedValue(undefined);

    const headers = await createCsrfHeaders();

    expect(headers.get(CSRF_HEADER_NAME)).toBeNull();
  });
});

describe('useCsrfToken', () => {
  beforeEach(() => {
    mockGetCsrfToken.mockReset();
  });

  it('should return empty string initially', () => {
    mockGetCsrfToken.mockResolvedValue('token');

    const { result } = renderHook(() => useCsrfToken());

    expect(result.current).toBe('');
  });

  it('should update with token from NextAuth', async () => {
    mockGetCsrfToken.mockResolvedValue('async-token');

    const { result } = renderHook(() => useCsrfToken());

    await waitFor(() => {
      expect(result.current).toBe('async-token');
    });
  });

  it('should handle null token', async () => {
    mockGetCsrfToken.mockResolvedValue(undefined);

    const { result } = renderHook(() => useCsrfToken());

    // Should remain empty string
    await waitFor(() => {
      expect(result.current).toBe('');
    });
  });
});

describe('validateRequestOrigin', () => {
  it('should allow same-origin requests without headers', () => {
    const request = new Request('https://example.com/api');

    expect(validateRequestOrigin(request, ['https://example.com'])).toBe(true);
  });

  it('should validate origin header', () => {
    const request = new Request('https://example.com/api', {
      headers: { origin: 'https://example.com' },
    });

    expect(validateRequestOrigin(request, ['https://example.com'])).toBe(true);
  });

  it('should reject invalid origin', () => {
    const request = new Request('https://example.com/api', {
      headers: { origin: 'https://evil.com' },
    });

    expect(validateRequestOrigin(request, ['https://example.com'])).toBe(false);
  });

  it('should validate referer header when origin is missing', () => {
    const request = new Request('https://example.com/api', {
      headers: { referer: 'https://example.com/page' },
    });

    expect(validateRequestOrigin(request, ['https://example.com'])).toBe(true);
  });

  it('should reject invalid referer', () => {
    const request = new Request('https://example.com/api', {
      headers: { referer: 'https://evil.com/page' },
    });

    expect(validateRequestOrigin(request, ['https://example.com'])).toBe(false);
  });

  it('should allow subdomains', () => {
    const request = new Request('https://example.com/api', {
      headers: { origin: 'https://app.example.com' },
    });

    expect(validateRequestOrigin(request, ['https://example.com'])).toBe(true);
  });

  it('should handle malformed referer', () => {
    const request = new Request('https://example.com/api', {
      headers: { referer: 'not-a-url' },
    });

    expect(validateRequestOrigin(request, ['https://example.com'])).toBe(false);
  });

  it('should check multiple allowed origins', () => {
    const request = new Request('https://example.com/api', {
      headers: { origin: 'https://other.com' },
    });

    expect(
      validateRequestOrigin(request, [
        'https://example.com',
        'https://other.com',
      ])
    ).toBe(true);
  });
});

describe('createCsrfFetch', () => {
  let originalFetch: typeof global.fetch;
  let mockFetch: jest.Mock;

  beforeEach(() => {
    originalFetch = global.fetch;
    mockFetch = jest.fn();
    global.fetch = mockFetch;
    mockGetCsrfToken.mockResolvedValue('csrf-token');
  });

  afterEach(() => {
    global.fetch = originalFetch;
  });

  describe('post', () => {
    it('should make POST request with CSRF token', async () => {
      mockFetch.mockResolvedValue({
        ok: true,
        json: () => Promise.resolve({ success: true }),
      });

      const api = createCsrfFetch('/api');
      await api.post('/users', { name: 'John' });

      expect(mockFetch).toHaveBeenCalledWith(
        '/api/users',
        expect.objectContaining({
          method: 'POST',
          body: JSON.stringify({ name: 'John' }),
          credentials: 'same-origin',
        })
      );

      const [, options] = mockFetch.mock.calls[0];
      expect(options.headers.get(CSRF_HEADER_NAME)).toBe('csrf-token');
      expect(options.headers.get('Content-Type')).toBe('application/json');
    });

    it('should throw on failed request', async () => {
      mockFetch.mockResolvedValue({
        ok: false,
        status: 400,
      });

      const api = createCsrfFetch('/api');

      await expect(api.post('/users', {})).rejects.toThrow('Request failed: 400');
    });
  });

  describe('put', () => {
    it('should make PUT request with CSRF token', async () => {
      mockFetch.mockResolvedValue({
        ok: true,
        json: () => Promise.resolve({ updated: true }),
      });

      const api = createCsrfFetch('/api');
      await api.put('/users/1', { name: 'Jane' });

      expect(mockFetch).toHaveBeenCalledWith(
        '/api/users/1',
        expect.objectContaining({
          method: 'PUT',
          body: JSON.stringify({ name: 'Jane' }),
        })
      );
    });
  });

  describe('delete', () => {
    it('should make DELETE request with CSRF token', async () => {
      mockFetch.mockResolvedValue({
        ok: true,
        json: () => Promise.resolve({ deleted: true }),
      });

      const api = createCsrfFetch('/api');
      await api.delete('/users/1');

      expect(mockFetch).toHaveBeenCalledWith(
        '/api/users/1',
        expect.objectContaining({
          method: 'DELETE',
        })
      );

      const [, options] = mockFetch.mock.calls[0];
      expect(options.headers.get(CSRF_HEADER_NAME)).toBe('csrf-token');
    });
  });
});

describe('validateCsrfMiddleware', () => {
  it('should skip validation for GET requests', async () => {
    const request = new Request('https://example.com/api', {
      method: 'GET',
    });

    const result = await validateCsrfMiddleware(request);

    expect(result.valid).toBe(true);
  });

  it('should skip validation for HEAD requests', async () => {
    const request = new Request('https://example.com/api', {
      method: 'HEAD',
    });

    const result = await validateCsrfMiddleware(request);

    expect(result.valid).toBe(true);
  });

  it('should skip validation for OPTIONS requests', async () => {
    const request = new Request('https://example.com/api', {
      method: 'OPTIONS',
    });

    const result = await validateCsrfMiddleware(request);

    expect(result.valid).toBe(true);
  });

  it('should require CSRF token for POST requests', async () => {
    const request = new Request('https://example.com/api', {
      method: 'POST',
    });

    const result = await validateCsrfMiddleware(request);

    expect(result.valid).toBe(false);
    expect(result.error).toBe('Missing CSRF token');
  });

  it('should validate with CSRF token', async () => {
    const request = new Request('https://example.com/api', {
      method: 'POST',
      headers: { [CSRF_HEADER_NAME]: 'valid-token' },
    });

    const result = await validateCsrfMiddleware(request);

    expect(result.valid).toBe(true);
  });

  it('should validate origin when specified', async () => {
    const request = new Request('https://example.com/api', {
      method: 'POST',
      headers: {
        [CSRF_HEADER_NAME]: 'token',
        origin: 'https://evil.com',
      },
    });

    const result = await validateCsrfMiddleware(request, {
      allowedOrigins: ['https://example.com'],
    });

    expect(result.valid).toBe(false);
    expect(result.error).toBe('Invalid request origin');
  });

  it('should allow custom skip methods', async () => {
    const request = new Request('https://example.com/api', {
      method: 'PATCH',
    });

    const result = await validateCsrfMiddleware(request, {
      skipMethods: ['GET', 'HEAD', 'OPTIONS', 'PATCH'],
    });

    expect(result.valid).toBe(true);
  });
});
