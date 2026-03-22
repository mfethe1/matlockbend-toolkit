import { getSafeRedirectUrl } from '@/lib/utils';
import {
  ApiError,
  NetworkError,
  TimeoutError,
  CancelledError,
  ValidationError,
} from '@/lib/api';
import { z } from 'zod';

// ============================================================================
// Security Utility Tests
// ============================================================================

describe('getSafeRedirectUrl', () => {
  describe('valid relative URLs', () => {
    it('allows simple relative paths', () => {
      expect(getSafeRedirectUrl('/dashboard')).toBe('/dashboard');
      expect(getSafeRedirectUrl('/settings')).toBe('/settings');
      expect(getSafeRedirectUrl('/user/profile')).toBe('/user/profile');
    });

    it('allows relative paths with query parameters', () => {
      expect(getSafeRedirectUrl('/dashboard?tab=billing')).toBe('/dashboard?tab=billing');
      expect(getSafeRedirectUrl('/search?q=test&page=1')).toBe('/search?q=test&page=1');
    });

    it('allows relative paths with hash fragments', () => {
      expect(getSafeRedirectUrl('/docs#section')).toBe('/docs#section');
    });
  });

  describe('dangerous URLs blocked', () => {
    it('blocks absolute URLs', () => {
      expect(getSafeRedirectUrl('https://evil.com')).toBe('/dashboard');
      expect(getSafeRedirectUrl('http://evil.com')).toBe('/dashboard');
      expect(getSafeRedirectUrl('ftp://evil.com')).toBe('/dashboard');
    });

    it('blocks protocol-relative URLs', () => {
      expect(getSafeRedirectUrl('//evil.com')).toBe('/dashboard');
      expect(getSafeRedirectUrl('//evil.com/path')).toBe('/dashboard');
    });

    it('blocks javascript: URLs', () => {
      expect(getSafeRedirectUrl('javascript:alert(1)')).toBe('/dashboard');
      expect(getSafeRedirectUrl('JAVASCRIPT:alert(1)')).toBe('/dashboard');
      expect(getSafeRedirectUrl('/path?next=javascript:alert(1)')).toBe('/path?next=javascript:alert(1)');
    });

    it('blocks data: URLs', () => {
      expect(getSafeRedirectUrl('data:text/html,<script>alert(1)</script>')).toBe('/dashboard');
    });

    it('blocks vbscript: URLs', () => {
      expect(getSafeRedirectUrl('vbscript:msgbox(1)')).toBe('/dashboard');
    });

    it('blocks backslash tricks', () => {
      expect(getSafeRedirectUrl('/\\evil.com')).toBe('/dashboard');
    });

    it('blocks Windows paths', () => {
      expect(getSafeRedirectUrl('/C:/Windows/System32')).toBe('/dashboard');
    });

    it('blocks control characters', () => {
      expect(getSafeRedirectUrl('/path\x00evil')).toBe('/dashboard');
      expect(getSafeRedirectUrl('/path\nheader: injection')).toBe('/dashboard');
    });
  });

  describe('null and empty handling', () => {
    it('returns fallback for null', () => {
      expect(getSafeRedirectUrl(null)).toBe('/dashboard');
    });

    it('returns fallback for empty string', () => {
      expect(getSafeRedirectUrl('')).toBe('/dashboard');
    });

    it('uses custom fallback when provided', () => {
      expect(getSafeRedirectUrl(null, '/home')).toBe('/home');
      expect(getSafeRedirectUrl('https://evil.com', '/home')).toBe('/home');
    });
  });

  describe('edge cases', () => {
    it('handles whitespace', () => {
      expect(getSafeRedirectUrl('  /dashboard  ')).toBe('/dashboard');
    });

    it('preserves encoded characters in path', () => {
      expect(getSafeRedirectUrl('/search?q=hello%20world')).toBe('/search?q=hello%20world');
    });
  });
});

// ============================================================================
// API Error Type Tests
// ============================================================================

describe('ApiError', () => {
  it('creates error with status and message', () => {
    const error = new ApiError(404, 'Not found');
    expect(error.status).toBe(404);
    expect(error.message).toBe('Not found');
    expect(error.name).toBe('ApiError');
  });

  it('includes field errors when provided', () => {
    const errors = { email: ['Invalid email'] };
    const error = new ApiError(422, 'Validation failed', errors);
    expect(error.errors).toEqual(errors);
  });

  describe('error type helpers', () => {
    it('identifies client errors (4xx)', () => {
      expect(new ApiError(400, 'Bad request').isClientError).toBe(true);
      expect(new ApiError(404, 'Not found').isClientError).toBe(true);
      expect(new ApiError(500, 'Server error').isClientError).toBe(false);
    });

    it('identifies server errors (5xx)', () => {
      expect(new ApiError(500, 'Internal error').isServerError).toBe(true);
      expect(new ApiError(503, 'Unavailable').isServerError).toBe(true);
      expect(new ApiError(400, 'Bad request').isServerError).toBe(false);
    });

    it('identifies auth errors (401)', () => {
      expect(new ApiError(401, 'Unauthorized').isAuthError).toBe(true);
      expect(new ApiError(403, 'Forbidden').isAuthError).toBe(false);
    });

    it('identifies forbidden errors (403)', () => {
      expect(new ApiError(403, 'Forbidden').isForbidden).toBe(true);
      expect(new ApiError(401, 'Unauthorized').isForbidden).toBe(false);
    });

    it('identifies not found errors (404)', () => {
      expect(new ApiError(404, 'Not found').isNotFound).toBe(true);
      expect(new ApiError(400, 'Bad request').isNotFound).toBe(false);
    });

    it('identifies rate limited errors (429)', () => {
      expect(new ApiError(429, 'Too many requests').isRateLimited).toBe(true);
      expect(new ApiError(400, 'Bad request').isRateLimited).toBe(false);
    });

    it('identifies retryable errors', () => {
      // Server errors are retryable
      expect(new ApiError(500, 'Internal error').isRetryable).toBe(true);
      expect(new ApiError(502, 'Bad gateway').isRetryable).toBe(true);
      expect(new ApiError(503, 'Unavailable').isRetryable).toBe(true);
      expect(new ApiError(429, 'Rate limited').isRetryable).toBe(true);
      // Client errors are not retryable
      expect(new ApiError(400, 'Bad request').isRetryable).toBe(false);
      expect(new ApiError(404, 'Not found').isRetryable).toBe(false);
    });
  });
});

describe('NetworkError', () => {
  it('creates error with default message', () => {
    const error = new NetworkError();
    expect(error.message).toBe('Network request failed');
    expect(error.name).toBe('NetworkError');
  });

  it('creates error with custom message', () => {
    const error = new NetworkError('Custom network error');
    expect(error.message).toBe('Custom network error');
  });
});

describe('TimeoutError', () => {
  it('creates error with default message', () => {
    const error = new TimeoutError();
    expect(error.message).toBe('Request timed out');
    expect(error.name).toBe('TimeoutError');
  });
});

describe('CancelledError', () => {
  it('creates error with default message', () => {
    const error = new CancelledError();
    expect(error.message).toBe('Request was cancelled');
    expect(error.name).toBe('CancelledError');
  });
});

describe('ValidationError', () => {
  it('creates error with issues', () => {
    const issues: z.ZodIssue[] = [
      {
        code: 'invalid_type',
        expected: 'string',
        received: 'number',
        path: ['email'],
        message: 'Expected string, received number',
      },
    ];
    const error = new ValidationError('Validation failed', issues);
    expect(error.message).toBe('Validation failed');
    expect(error.issues).toEqual(issues);
    expect(error.name).toBe('ValidationError');
  });
});
