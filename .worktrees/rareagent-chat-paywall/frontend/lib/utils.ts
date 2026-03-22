import { clsx, type ClassValue } from "clsx"
import { twMerge } from "tailwind-merge"

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

/**
 * Get a safe redirect URL, validating it's a relative path
 */
export function getSafeRedirectUrl(url: string | null | undefined, defaultUrl: string = '/dashboard'): string {
  if (!url) return defaultUrl;
  // Only allow relative URLs starting with /
  if (url.startsWith('/') && !url.startsWith('//')) {
    return url;
  }
  return defaultUrl;
}

/**
 * Extract user-friendly error message from various error types
 */
export function getErrorMessage(error: unknown, fallback: string = 'An unexpected error occurred'): string {
  if (error instanceof Error) {
    return error.message;
  }
  if (typeof error === 'string') {
    return error;
  }
  if (error && typeof error === 'object' && 'message' in error) {
    return String((error as { message: unknown }).message);
  }
  return fallback;
}

/**
 * Format a date for display (alias for formatDisplayDate)
 */
export function formatDate(date: Date | string | null | undefined, options?: Intl.DateTimeFormatOptions): string {
  if (!date) return 'N/A';
  const dateObj = typeof date === 'string' ? new Date(date) : date;
  if (isNaN(dateObj.getTime())) return 'Invalid date';
  return dateObj.toLocaleDateString('en-US', options || {
    year: 'numeric',
    month: 'short',
    day: 'numeric'
  });
}

/**
 * Format a date for display
 */
export function formatDisplayDate(date: Date | string | null | undefined, options?: Intl.DateTimeFormatOptions): string {
  return formatDate(date, options);
}

/**
 * Format a number for display
 */
export function formatNumber(num: number, options?: Intl.NumberFormatOptions): string {
  return new Intl.NumberFormat('en-US', options).format(num);
}

/**
 * Format currency for display
 */
export function formatCurrency(amount: number, currency: string = 'USD'): string {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency
  }).format(amount);
}


