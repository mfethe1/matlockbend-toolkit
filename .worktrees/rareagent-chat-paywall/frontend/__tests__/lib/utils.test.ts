import { cn, formatCurrency, formatDate, formatNumber, getErrorMessage, formatDisplayDate } from '@/lib/utils';

describe('cn utility', () => {
  it('merges class names', () => {
    const result = cn('foo', 'bar');
    expect(result).toBe('foo bar');
  });

  it('handles conditional classes', () => {
    const result = cn('foo', false && 'bar', 'baz');
    expect(result).toBe('foo baz');
  });

  it('merges Tailwind classes correctly', () => {
    const result = cn('px-2 py-1', 'px-4');
    expect(result).toBe('py-1 px-4');
  });

  it('handles arrays of classes', () => {
    const result = cn(['foo', 'bar'], 'baz');
    expect(result).toBe('foo bar baz');
  });

  it('handles objects with boolean values', () => {
    const result = cn({ foo: true, bar: false, baz: true });
    expect(result).toBe('foo baz');
  });
});

describe('formatCurrency', () => {
  it('formats USD currency', () => {
    const result = formatCurrency(99);
    expect(result).toBe('$99.00');
  });

  it('formats large amounts', () => {
    const result = formatCurrency(1234.56);
    expect(result).toBe('$1,234.56');
  });

  it('formats different currencies', () => {
    const result = formatCurrency(99, 'EUR');
    expect(result).toContain('99');
  });

  it('handles zero', () => {
    const result = formatCurrency(0);
    expect(result).toBe('$0.00');
  });
});

describe('formatDate', () => {
  it('formats date string', () => {
    const result = formatDate('2024-01-15');
    expect(result).toBe('January 15, 2024');
  });

  it('formats Date object', () => {
    const result = formatDate(new Date('2024-12-25'));
    expect(result).toBe('December 25, 2024');
  });
});

describe('formatNumber', () => {
  it('formats small numbers as-is', () => {
    expect(formatNumber(123)).toBe('123');
    expect(formatNumber(999)).toBe('999');
  });

  it('formats thousands with K suffix', () => {
    expect(formatNumber(1000)).toBe('1.0K');
    expect(formatNumber(1500)).toBe('1.5K');
    expect(formatNumber(12345)).toBe('12.3K');
  });

  it('formats millions with M suffix', () => {
    expect(formatNumber(1000000)).toBe('1.0M');
    expect(formatNumber(5500000)).toBe('5.5M');
  });

  it('handles zero', () => {
    expect(formatNumber(0)).toBe('0');
  });
});

describe('getErrorMessage', () => {
  it('extracts message from Error instance', () => {
    const error = new Error('Something went wrong');
    expect(getErrorMessage(error)).toBe('Something went wrong');
  });

  it('returns string errors as-is', () => {
    expect(getErrorMessage('Custom error')).toBe('Custom error');
  });

  it('extracts message from objects with message property', () => {
    const error = { message: 'Object error message' };
    expect(getErrorMessage(error)).toBe('Object error message');
  });

  it('returns default message for unknown error types', () => {
    expect(getErrorMessage(null)).toBe('An unexpected error occurred');
    expect(getErrorMessage(undefined)).toBe('An unexpected error occurred');
    expect(getErrorMessage(123)).toBe('An unexpected error occurred');
  });

  it('uses custom default message when provided', () => {
    expect(getErrorMessage(null, 'Custom default')).toBe('Custom default');
  });
});

describe('formatDisplayDate', () => {
  it('formats date string with default options', () => {
    const result = formatDisplayDate('2024-01-15');
    expect(result).toBe('January 15, 2024');
  });

  it('formats Date object with default options', () => {
    const result = formatDisplayDate(new Date('2024-12-25'));
    expect(result).toBe('December 25, 2024');
  });

  it('supports custom formatting options', () => {
    const result = formatDisplayDate('2024-01-15', { month: 'short', day: 'numeric' });
    expect(result).toBe('Jan 15');
  });

  it('formats with year only', () => {
    const result = formatDisplayDate('2024-06-01', { year: 'numeric' });
    expect(result).toBe('2024');
  });
});
