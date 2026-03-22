import { ApiError } from '@/lib/api';

/**
 * Comprehensive Error Handling Tests
 * Tests for error propagation, recovery, and user feedback
 */

describe('Error Handling Patterns', () => {
  describe('ApiError Class', () => {
    it('preserves stack trace', () => {
      const error = new ApiError(500, 'Server error');
      expect(error.stack).toBeDefined();
      expect(error.stack).toContain('ApiError');
    });

    it('is catchable as Error', () => {
      const error = new ApiError(400, 'Bad request');

      try {
        throw error;
      } catch (e) {
        expect(e instanceof Error).toBe(true);
        expect(e instanceof ApiError).toBe(true);
      }
    });

    it('serializes to JSON correctly', () => {
      const error = new ApiError(422, 'Validation failed', {
        email: ['Invalid email'],
      });

      const json = JSON.stringify({
        status: error.status,
        message: error.message,
        errors: error.errors,
      });

      const parsed = JSON.parse(json);
      expect(parsed.status).toBe(422);
      expect(parsed.message).toBe('Validation failed');
      expect(parsed.errors.email).toEqual(['Invalid email']);
    });

    it('handles undefined errors property', () => {
      const error = new ApiError(500, 'Error');
      expect(error.errors).toBeUndefined();
    });

    it('handles empty errors object', () => {
      const error = new ApiError(422, 'Validation', {});
      expect(error.errors).toEqual({});
    });

    it('handles multiple field errors', () => {
      const error = new ApiError(422, 'Validation', {
        email: ['Invalid', 'Already exists'],
        password: ['Too short', 'Missing uppercase', 'Missing number'],
      });

      expect(error.errors?.email).toHaveLength(2);
      expect(error.errors?.password).toHaveLength(3);
    });
  });

  describe('Error Message Extraction', () => {
    function extractErrorMessage(error: unknown): string {
      if (error instanceof ApiError) {
        return error.message;
      }
      if (error instanceof Error) {
        return error.message;
      }
      if (typeof error === 'string') {
        return error;
      }
      if (error && typeof error === 'object' && 'message' in error) {
        return String((error as { message: unknown }).message);
      }
      return 'An unexpected error occurred';
    }

    it('extracts message from ApiError', () => {
      const error = new ApiError(400, 'Bad request');
      expect(extractErrorMessage(error)).toBe('Bad request');
    });

    it('extracts message from Error', () => {
      const error = new Error('Standard error');
      expect(extractErrorMessage(error)).toBe('Standard error');
    });

    it('extracts message from TypeError', () => {
      const error = new TypeError('Type mismatch');
      expect(extractErrorMessage(error)).toBe('Type mismatch');
    });

    it('handles string errors', () => {
      expect(extractErrorMessage('String error')).toBe('String error');
    });

    it('handles object with message property', () => {
      const error = { message: 'Object error' };
      expect(extractErrorMessage(error)).toBe('Object error');
    });

    it('handles null', () => {
      expect(extractErrorMessage(null)).toBe('An unexpected error occurred');
    });

    it('handles undefined', () => {
      expect(extractErrorMessage(undefined)).toBe('An unexpected error occurred');
    });

    it('handles number', () => {
      expect(extractErrorMessage(404)).toBe('An unexpected error occurred');
    });

    it('handles empty object', () => {
      expect(extractErrorMessage({})).toBe('An unexpected error occurred');
    });
  });

  describe('Error Recovery Strategies', () => {
    async function withRetry<T>(
      fn: () => Promise<T>,
      maxRetries: number = 3,
      delay: number = 100
    ): Promise<T> {
      let lastError: Error | undefined;

      for (let attempt = 0; attempt <= maxRetries; attempt++) {
        try {
          return await fn();
        } catch (error) {
          lastError = error instanceof Error ? error : new Error(String(error));

          // Don't retry on client errors (4xx)
          if (error instanceof ApiError && error.status >= 400 && error.status < 500) {
            throw error;
          }

          if (attempt < maxRetries) {
            await new Promise(resolve => setTimeout(resolve, delay * Math.pow(2, attempt)));
          }
        }
      }

      throw lastError;
    }

    it('succeeds on first try', async () => {
      const fn = jest.fn().mockResolvedValue('success');

      const result = await withRetry(fn);

      expect(result).toBe('success');
      expect(fn).toHaveBeenCalledTimes(1);
    });

    it('retries on server error', async () => {
      const fn = jest.fn()
        .mockRejectedValueOnce(new ApiError(500, 'Server error'))
        .mockRejectedValueOnce(new ApiError(503, 'Service unavailable'))
        .mockResolvedValue('success');

      const result = await withRetry(fn, 3, 10);

      expect(result).toBe('success');
      expect(fn).toHaveBeenCalledTimes(3);
    });

    it('does not retry on client error', async () => {
      const fn = jest.fn().mockRejectedValue(new ApiError(400, 'Bad request'));

      await expect(withRetry(fn, 3, 10)).rejects.toMatchObject({
        status: 400,
      });

      expect(fn).toHaveBeenCalledTimes(1);
    });

    it('does not retry on 401', async () => {
      const fn = jest.fn().mockRejectedValue(new ApiError(401, 'Unauthorized'));

      await expect(withRetry(fn, 3, 10)).rejects.toMatchObject({
        status: 401,
      });

      expect(fn).toHaveBeenCalledTimes(1);
    });

    it('does not retry on 403', async () => {
      const fn = jest.fn().mockRejectedValue(new ApiError(403, 'Forbidden'));

      await expect(withRetry(fn, 3, 10)).rejects.toMatchObject({
        status: 403,
      });

      expect(fn).toHaveBeenCalledTimes(1);
    });

    it('does not retry on 404', async () => {
      const fn = jest.fn().mockRejectedValue(new ApiError(404, 'Not found'));

      await expect(withRetry(fn, 3, 10)).rejects.toMatchObject({
        status: 404,
      });

      expect(fn).toHaveBeenCalledTimes(1);
    });

    it('does not retry on 422', async () => {
      const fn = jest.fn().mockRejectedValue(new ApiError(422, 'Validation error'));

      await expect(withRetry(fn, 3, 10)).rejects.toMatchObject({
        status: 422,
      });

      expect(fn).toHaveBeenCalledTimes(1);
    });

    it('exhausts retries and throws last error', async () => {
      const fn = jest.fn().mockRejectedValue(new ApiError(500, 'Persistent error'));

      await expect(withRetry(fn, 2, 10)).rejects.toMatchObject({
        status: 500,
        message: 'Persistent error',
      });

      expect(fn).toHaveBeenCalledTimes(3); // initial + 2 retries
    });

    it('handles non-ApiError errors', async () => {
      const fn = jest.fn().mockRejectedValue(new Error('Network error'));

      await expect(withRetry(fn, 1, 10)).rejects.toThrow('Network error');

      expect(fn).toHaveBeenCalledTimes(2);
    });
  });

  describe('Error Status Code Classification', () => {
    function classifyError(status: number): string {
      if (status >= 500) return 'server_error';
      if (status === 429) return 'rate_limited';
      if (status === 404) return 'not_found';
      if (status === 403) return 'forbidden';
      if (status === 401) return 'unauthorized';
      if (status === 400) return 'bad_request';
      if (status >= 400) return 'client_error';
      return 'unknown';
    }

    it('classifies 500 as server_error', () => {
      expect(classifyError(500)).toBe('server_error');
    });

    it('classifies 502 as server_error', () => {
      expect(classifyError(502)).toBe('server_error');
    });

    it('classifies 503 as server_error', () => {
      expect(classifyError(503)).toBe('server_error');
    });

    it('classifies 429 as rate_limited', () => {
      expect(classifyError(429)).toBe('rate_limited');
    });

    it('classifies 404 as not_found', () => {
      expect(classifyError(404)).toBe('not_found');
    });

    it('classifies 403 as forbidden', () => {
      expect(classifyError(403)).toBe('forbidden');
    });

    it('classifies 401 as unauthorized', () => {
      expect(classifyError(401)).toBe('unauthorized');
    });

    it('classifies 400 as bad_request', () => {
      expect(classifyError(400)).toBe('bad_request');
    });

    it('classifies 422 as client_error', () => {
      expect(classifyError(422)).toBe('client_error');
    });

    it('classifies 418 as client_error', () => {
      expect(classifyError(418)).toBe('client_error');
    });
  });

  describe('User-Friendly Error Messages', () => {
    function getUserFriendlyMessage(error: unknown): string {
      if (error instanceof ApiError) {
        switch (error.status) {
          case 400:
            return 'The request was invalid. Please check your input.';
          case 401:
            return 'Your session has expired. Please sign in again.';
          case 403:
            return 'You do not have permission to perform this action.';
          case 404:
            return 'The requested resource was not found.';
          case 409:
            return 'This action conflicts with existing data.';
          case 422:
            return error.message || 'Please check your input and try again.';
          case 429:
            return 'Too many requests. Please wait a moment and try again.';
          case 500:
          case 502:
          case 503:
            return 'Our servers are experiencing issues. Please try again later.';
          default:
            return 'An unexpected error occurred. Please try again.';
        }
      }

      if (error instanceof TypeError && error.message.includes('fetch')) {
        return 'Unable to connect to the server. Please check your internet connection.';
      }

      return 'An unexpected error occurred. Please try again.';
    }

    it('returns friendly message for 400', () => {
      const error = new ApiError(400, 'Bad request');
      expect(getUserFriendlyMessage(error)).toContain('invalid');
    });

    it('returns session expired for 401', () => {
      const error = new ApiError(401, 'Unauthorized');
      expect(getUserFriendlyMessage(error)).toContain('session');
    });

    it('returns permission message for 403', () => {
      const error = new ApiError(403, 'Forbidden');
      expect(getUserFriendlyMessage(error)).toContain('permission');
    });

    it('returns not found message for 404', () => {
      const error = new ApiError(404, 'Not found');
      expect(getUserFriendlyMessage(error)).toContain('not found');
    });

    it('returns conflict message for 409', () => {
      const error = new ApiError(409, 'Conflict');
      expect(getUserFriendlyMessage(error)).toContain('conflicts');
    });

    it('returns validation message for 422', () => {
      const error = new ApiError(422, 'Email is invalid');
      expect(getUserFriendlyMessage(error)).toBe('Email is invalid');
    });

    it('returns rate limit message for 429', () => {
      const error = new ApiError(429, 'Rate limited');
      expect(getUserFriendlyMessage(error)).toContain('Too many requests');
    });

    it('returns server error message for 500', () => {
      const error = new ApiError(500, 'Internal error');
      expect(getUserFriendlyMessage(error)).toContain('servers');
    });

    it('returns server error message for 502', () => {
      const error = new ApiError(502, 'Bad gateway');
      expect(getUserFriendlyMessage(error)).toContain('servers');
    });

    it('returns server error message for 503', () => {
      const error = new ApiError(503, 'Service unavailable');
      expect(getUserFriendlyMessage(error)).toContain('servers');
    });

    it('returns connection message for fetch TypeError', () => {
      const error = new TypeError('Failed to fetch');
      expect(getUserFriendlyMessage(error)).toContain('internet connection');
    });

    it('returns generic message for unknown error', () => {
      expect(getUserFriendlyMessage(null)).toContain('unexpected');
    });
  });

  describe('Field-Level Error Extraction', () => {
    function getFieldErrors(error: unknown): Record<string, string> {
      if (!(error instanceof ApiError) || !error.errors) {
        return {};
      }

      const fieldErrors: Record<string, string> = {};
      for (const [field, messages] of Object.entries(error.errors)) {
        if (Array.isArray(messages) && messages.length > 0) {
          fieldErrors[field] = messages[0]; // Take first error
        }
      }
      return fieldErrors;
    }

    it('extracts single field error', () => {
      const error = new ApiError(422, 'Validation', {
        email: ['Invalid email format'],
      });

      expect(getFieldErrors(error)).toEqual({
        email: 'Invalid email format',
      });
    });

    it('extracts multiple field errors', () => {
      const error = new ApiError(422, 'Validation', {
        email: ['Invalid email'],
        password: ['Too short'],
      });

      expect(getFieldErrors(error)).toEqual({
        email: 'Invalid email',
        password: 'Too short',
      });
    });

    it('takes first error when multiple per field', () => {
      const error = new ApiError(422, 'Validation', {
        password: ['Too short', 'Missing uppercase', 'Missing number'],
      });

      expect(getFieldErrors(error)).toEqual({
        password: 'Too short',
      });
    });

    it('returns empty object for non-ApiError', () => {
      expect(getFieldErrors(new Error('Error'))).toEqual({});
    });

    it('returns empty object for ApiError without errors', () => {
      const error = new ApiError(500, 'Server error');
      expect(getFieldErrors(error)).toEqual({});
    });

    it('skips empty arrays', () => {
      const error = new ApiError(422, 'Validation', {
        email: [],
        password: ['Error'],
      });

      expect(getFieldErrors(error)).toEqual({
        password: 'Error',
      });
    });
  });

  describe('Error Logging', () => {
    function logError(error: unknown, context?: Record<string, unknown>): void {
      const logEntry = {
        timestamp: new Date().toISOString(),
        error: {
          name: error instanceof Error ? error.name : 'UnknownError',
          message: error instanceof Error ? error.message : String(error),
          stack: error instanceof Error ? error.stack : undefined,
          ...(error instanceof ApiError && {
            status: error.status,
            errors: error.errors,
          }),
        },
        context,
      };

      // In real app, this would send to logging service
      console.error(JSON.stringify(logEntry));
    }

    beforeEach(() => {
      jest.spyOn(console, 'error').mockImplementation();
    });

    afterEach(() => {
      jest.restoreAllMocks();
    });

    it('logs ApiError with status', () => {
      const error = new ApiError(500, 'Server error');
      logError(error, { userId: '123' });

      expect(console.error).toHaveBeenCalled();
      const logArg = (console.error as jest.Mock).mock.calls[0][0];
      const parsed = JSON.parse(logArg);

      expect(parsed.error.status).toBe(500);
      expect(parsed.error.message).toBe('Server error');
      expect(parsed.context.userId).toBe('123');
    });

    it('logs standard Error', () => {
      const error = new Error('Standard error');
      logError(error);

      const logArg = (console.error as jest.Mock).mock.calls[0][0];
      const parsed = JSON.parse(logArg);

      expect(parsed.error.name).toBe('Error');
      expect(parsed.error.message).toBe('Standard error');
    });

    it('logs unknown error types', () => {
      logError('String error');

      const logArg = (console.error as jest.Mock).mock.calls[0][0];
      const parsed = JSON.parse(logArg);

      expect(parsed.error.name).toBe('UnknownError');
      expect(parsed.error.message).toBe('String error');
    });

    it('includes timestamp', () => {
      logError(new Error('Test'));

      const logArg = (console.error as jest.Mock).mock.calls[0][0];
      const parsed = JSON.parse(logArg);

      expect(parsed.timestamp).toBeDefined();
      expect(new Date(parsed.timestamp).getTime()).not.toBeNaN();
    });
  });
});
