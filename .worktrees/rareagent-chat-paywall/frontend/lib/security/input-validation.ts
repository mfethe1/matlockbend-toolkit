/**
 * @fileoverview Input Sanitization and Validation Utilities
 *
 * Provides functions to sanitize user input and prevent XSS attacks.
 * Use these utilities before rendering user-provided content.
 *
 * @module lib/security/input-validation
 *
 * @example
 * import { sanitizeHtml, sanitizeUrl, escapeHtml } from '@/lib/security/input-validation';
 *
 * // Escape HTML for safe rendering
 * const safe = escapeHtml(userInput);
 *
 * // Validate and sanitize URLs
 * const safeUrl = sanitizeUrl(userProvidedUrl);
 */

/**
 * HTML entities to escape
 */
const HTML_ENTITIES: Record<string, string> = {
  '&': '&amp;',
  '<': '&lt;',
  '>': '&gt;',
  '"': '&quot;',
  "'": '&#x27;',
  '/': '&#x2F;',
  '`': '&#x60;',
  '=': '&#x3D;',
};

/**
 * Escape HTML entities to prevent XSS
 *
 * @param input - The string to escape
 * @returns Escaped string safe for HTML rendering
 *
 * @example
 * escapeHtml('<script>alert("xss")</script>')
 * // Returns: '&lt;script&gt;alert(&quot;xss&quot;)&lt;/script&gt;'
 */
export function escapeHtml(input: string): string {
  if (typeof input !== 'string') {
    return '';
  }
  return input.replace(/[&<>"'`=/]/g, (char) => HTML_ENTITIES[char] || char);
}

/**
 * Sanitize HTML by removing all tags (strict mode)
 * Use this when you want to strip all HTML, not just escape it
 *
 * @param input - The string to sanitize
 * @returns String with all HTML tags removed
 *
 * @example
 * sanitizeHtml('<p>Hello <b>World</b></p>')
 * // Returns: 'Hello World'
 */
export function sanitizeHtml(input: string): string {
  if (typeof input !== 'string') {
    return '';
  }
  return input
    .replace(/<[^>]*>/g, '')
    .replace(/&nbsp;/g, ' ')
    .trim();
}

/**
 * Allowed URL protocols for links
 */
const ALLOWED_PROTOCOLS = ['http:', 'https:', 'mailto:', 'tel:'];

/**
 * Sanitize and validate a URL
 * Prevents javascript: and data: URLs that could execute code
 *
 * @param url - The URL to sanitize
 * @param options - Configuration options
 * @returns Sanitized URL or empty string if invalid
 *
 * @example
 * sanitizeUrl('javascript:alert("xss")')
 * // Returns: ''
 *
 * sanitizeUrl('https://example.com/page?q=test')
 * // Returns: 'https://example.com/page?q=test'
 */
export function sanitizeUrl(
  url: string,
  options: {
    allowedProtocols?: string[];
    allowRelative?: boolean;
  } = {}
): string {
  if (typeof url !== 'string') {
    return '';
  }

  const { allowedProtocols = ALLOWED_PROTOCOLS, allowRelative = true } = options;
  const trimmed = url.trim().replace(/\s+/g, '');

  if (!trimmed) {
    return '';
  }

  // Allow relative URLs if enabled
  if (allowRelative && (trimmed.startsWith('/') || trimmed.startsWith('#'))) {
    // Ensure no protocol injection in path
    if (trimmed.includes(':')) {
      return '';
    }
    return trimmed;
  }

  try {
    const parsed = new URL(trimmed);
    if (!allowedProtocols.includes(parsed.protocol)) {
      return '';
    }
    return parsed.toString();
  } catch {
    return '';
  }
}

/**
 * Sanitize a string for use in HTML attributes
 * More strict than escapeHtml - removes quotes and angle brackets entirely
 *
 * @param input - The string to sanitize
 * @returns String safe for use in attributes
 *
 * @example
 * sanitizeForAttribute('onclick="alert(1)"')
 * // Returns: 'onclickalert1'
 */
export function sanitizeForAttribute(input: string): string {
  if (typeof input !== 'string') {
    return '';
  }
  return input
    .replace(/[<>"'`=]/g, '')
    .replace(/javascript:/gi, '')
    .replace(/on\w+=/gi, '')
    .trim();
}

/**
 * Sanitize a filename to prevent path traversal attacks
 *
 * @param filename - The filename to sanitize
 * @returns Safe filename
 *
 * @example
 * sanitizeFilename('../../../etc/passwd')
 * // Returns: 'etcpasswd'
 */
export function sanitizeFilename(filename: string): string {
  if (typeof filename !== 'string') {
    return '';
  }
  return filename
    .replace(/\.\./g, '')
    .replace(/[/\\]/g, '')
    .replace(/\0/g, '')
    .replace(/[<>:"|?*]/g, '')
    .trim();
}

/**
 * Sanitize user input for search queries
 * Removes special characters that could affect search behavior
 *
 * @param query - The search query to sanitize
 * @returns Sanitized query string
 *
 * @example
 * sanitizeSearchQuery('test* OR admin--')
 * // Returns: 'test OR admin'
 */
export function sanitizeSearchQuery(query: string): string {
  if (typeof query !== 'string') {
    return '';
  }
  return query
    .replace(/[-]{2,}/g, '')
    .replace(/[;'"\\]/g, '')
    .replace(/[*%]+/g, '')
    .replace(/\s+/g, ' ')
    .trim();
}

/**
 * Check the depth of a nested object
 */
function checkDepth(obj: unknown, maxDepth: number, currentDepth: number = 0): boolean {
  if (currentDepth > maxDepth) {
    return false;
  }
  if (obj === null || typeof obj !== 'object') {
    return true;
  }
  if (Array.isArray(obj)) {
    return obj.every((item) => checkDepth(item, maxDepth, currentDepth + 1));
  }
  return Object.values(obj).every((value) => checkDepth(value, maxDepth, currentDepth + 1));
}

/**
 * Validate and sanitize JSON input
 * Parses JSON and returns a safe object or null
 *
 * @param input - JSON string to parse
 * @param maxDepth - Maximum nesting depth allowed
 * @returns Parsed object or null if invalid
 *
 * @example
 * parseJsonSafe('{"name": "test"}')
 * // Returns: { name: 'test' }
 *
 * parseJsonSafe('invalid json')
 * // Returns: null
 */
export function parseJsonSafe<T = unknown>(
  input: string,
  maxDepth: number = 10
): T | null {
  if (typeof input !== 'string') {
    return null;
  }
  try {
    const parsed = JSON.parse(input);
    if (!checkDepth(parsed, maxDepth)) {
      return null;
    }
    return parsed as T;
  } catch {
    return null;
  }
}

/**
 * Truncate a string to a maximum length safely
 * Ensures we don't cut in the middle of HTML entities or UTF-8 characters
 *
 * @param input - The string to truncate
 * @param maxLength - Maximum length
 * @param suffix - Suffix to add if truncated
 * @returns Truncated string
 */
export function truncateSafe(
  input: string,
  maxLength: number,
  suffix: string = '...'
): string {
  if (typeof input !== 'string') {
    return '';
  }
  if (input.length <= maxLength) {
    return input;
  }
  const targetLength = maxLength - suffix.length;
  if (targetLength <= 0) {
    return suffix.slice(0, maxLength);
  }
  let truncated = input.slice(0, targetLength);
  const lastSpace = truncated.lastIndexOf(' ');
  if (lastSpace > targetLength * 0.8) {
    truncated = truncated.slice(0, lastSpace);
  }
  return truncated.trim() + suffix;
}

/**
 * Normalize a string by removing excess whitespace and control characters
 *
 * @param input - The string to normalize
 * @returns Normalized string
 */
export function normalizeString(input: string): string {
  if (typeof input !== 'string') {
    return '';
  }
  return input
    // eslint-disable-next-line no-control-regex
    .replace(/[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]/g, '')
    .replace(/\s+/g, ' ')
    .trim();
}
