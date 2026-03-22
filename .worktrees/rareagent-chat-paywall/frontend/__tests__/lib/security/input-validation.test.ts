import {
  escapeHtml,
  sanitizeHtml,
  sanitizeUrl,
  sanitizeForAttribute,
  sanitizeFilename,
  sanitizeSearchQuery,
  parseJsonSafe,
  truncateSafe,
  normalizeString,
} from '@/lib/security/input-validation';

describe('Input Validation Utilities', () => {
  describe('escapeHtml', () => {
    it('escapes HTML special characters', () => {
      expect(escapeHtml('<script>alert("xss")</script>')).toBe(
        '&lt;script&gt;alert(&quot;xss&quot;)&lt;&#x2F;script&gt;'
      );
    });

    it('escapes ampersands', () => {
      expect(escapeHtml('foo & bar')).toBe('foo &amp; bar');
    });

    it('escapes quotes', () => {
      expect(escapeHtml('say "hello"')).toBe('say &quot;hello&quot;');
      expect(escapeHtml("it's fine")).toBe("it&#x27;s fine");
    });

    it('handles non-string input', () => {
      // @ts-expect-error Testing invalid input
      expect(escapeHtml(null)).toBe('');
      // @ts-expect-error Testing invalid input
      expect(escapeHtml(undefined)).toBe('');
      // @ts-expect-error Testing invalid input
      expect(escapeHtml(123)).toBe('');
    });

    it('handles empty string', () => {
      expect(escapeHtml('')).toBe('');
    });
  });

  describe('sanitizeHtml', () => {
    it('removes all HTML tags', () => {
      expect(sanitizeHtml('<p>Hello <b>World</b></p>')).toBe('Hello World');
    });

    it('removes script tags', () => {
      expect(sanitizeHtml('<script>alert("xss")</script>')).toBe('alert("xss")');
    });

    it('handles nbsp entities', () => {
      expect(sanitizeHtml('Hello&nbsp;World')).toBe('Hello World');
    });

    it('handles non-string input', () => {
      // @ts-expect-error Testing invalid input
      expect(sanitizeHtml(null)).toBe('');
    });
  });

  describe('sanitizeUrl', () => {
    it('allows valid https URLs', () => {
      expect(sanitizeUrl('https://example.com/page?q=test')).toBe(
        'https://example.com/page?q=test'
      );
    });

    it('allows valid http URLs', () => {
      expect(sanitizeUrl('http://example.com')).toBe('http://example.com/');
    });

    it('blocks javascript: URLs', () => {
      expect(sanitizeUrl('javascript:alert("xss")')).toBe('');
    });

    it('blocks data: URLs', () => {
      expect(sanitizeUrl('data:text/html,<script>alert("xss")</script>')).toBe('');
    });

    it('allows relative URLs by default', () => {
      expect(sanitizeUrl('/path/to/page')).toBe('/path/to/page');
      expect(sanitizeUrl('#section')).toBe('#section');
    });

    it('blocks relative URLs with protocol injection', () => {
      expect(sanitizeUrl('/javascript:alert(1)')).toBe('');
    });

    it('can block relative URLs', () => {
      expect(sanitizeUrl('/path', { allowRelative: false })).toBe('');
    });

    it('allows custom protocols', () => {
      expect(
        sanitizeUrl('ftp://example.com/file', {
          allowedProtocols: ['ftp:'],
        })
      ).toBe('ftp://example.com/file');
    });

    it('handles non-string input', () => {
      // @ts-expect-error Testing invalid input
      expect(sanitizeUrl(null)).toBe('');
    });

    it('handles empty string', () => {
      expect(sanitizeUrl('')).toBe('');
      expect(sanitizeUrl('   ')).toBe('');
    });
  });

  describe('sanitizeForAttribute', () => {
    it('removes quotes and angle brackets', () => {
      expect(sanitizeForAttribute('value with "quotes"')).toBe('value with quotes');
    });

    it('removes event handlers', () => {
      expect(sanitizeForAttribute('onclick="alert(1)"')).toBe('clickalert(1)');
    });

    it('removes javascript: protocol', () => {
      expect(sanitizeForAttribute('javascript:alert(1)')).toBe('alert(1)');
    });

    it('handles non-string input', () => {
      // @ts-expect-error Testing invalid input
      expect(sanitizeForAttribute(null)).toBe('');
    });
  });

  describe('sanitizeFilename', () => {
    it('removes path traversal attempts', () => {
      expect(sanitizeFilename('../../../etc/passwd')).toBe('etcpasswd');
    });

    it('removes forward and back slashes', () => {
      expect(sanitizeFilename('path/to/file')).toBe('pathtofile');
      expect(sanitizeFilename('path\\to\\file')).toBe('pathtofile');
    });

    it('removes null bytes', () => {
      expect(sanitizeFilename('file\x00.txt')).toBe('file.txt');
    });

    it('removes dangerous characters', () => {
      expect(sanitizeFilename('file<>:"|?*.txt')).toBe('file.txt');
    });

    it('handles non-string input', () => {
      // @ts-expect-error Testing invalid input
      expect(sanitizeFilename(null)).toBe('');
    });
  });

  describe('sanitizeSearchQuery', () => {
    it('removes SQL comment sequences', () => {
      expect(sanitizeSearchQuery('test--comment')).toBe('testcomment');
    });

    it('removes wildcards', () => {
      expect(sanitizeSearchQuery('test*')).toBe('test');
      expect(sanitizeSearchQuery('test%')).toBe('test');
    });

    it('removes quotes and backslashes', () => {
      expect(sanitizeSearchQuery("test'quote")).toBe('testquote');
      expect(sanitizeSearchQuery('test"quote')).toBe('testquote');
      expect(sanitizeSearchQuery('test\\escape')).toBe('testescape');
    });

    it('normalizes whitespace', () => {
      expect(sanitizeSearchQuery('  test   query  ')).toBe('test query');
    });

    it('handles non-string input', () => {
      // @ts-expect-error Testing invalid input
      expect(sanitizeSearchQuery(null)).toBe('');
    });
  });

  describe('parseJsonSafe', () => {
    it('parses valid JSON', () => {
      expect(parseJsonSafe('{"name": "test"}')).toEqual({ name: 'test' });
    });

    it('returns null for invalid JSON', () => {
      expect(parseJsonSafe('invalid json')).toBeNull();
    });

    it('rejects deeply nested objects', () => {
      const deepObject = '{"a":{"b":{"c":{"d":{"e":{"f":{"g":{"h":{"i":{"j":{"k":{"l":"deep"}}}}}}}}}}}}';
      expect(parseJsonSafe(deepObject, 5)).toBeNull();
    });

    it('accepts objects within depth limit', () => {
      const shallowObject = '{"a":{"b":{"c":"shallow"}}}';
      expect(parseJsonSafe(shallowObject, 5)).toEqual({ a: { b: { c: 'shallow' } } });
    });

    it('handles non-string input', () => {
      // @ts-expect-error Testing invalid input
      expect(parseJsonSafe(null)).toBeNull();
    });
  });

  describe('truncateSafe', () => {
    it('does not truncate short strings', () => {
      expect(truncateSafe('hello', 10)).toBe('hello');
    });

    it('truncates long strings with suffix', () => {
      expect(truncateSafe('hello world this is a long string', 20)).toBe('hello world this...');
    });

    it('breaks at word boundaries when possible', () => {
      const result = truncateSafe('The quick brown fox jumps over', 20);
      expect(result.endsWith('...')).toBe(true);
      expect(result.length).toBeLessThanOrEqual(20);
    });

    it('handles non-string input', () => {
      // @ts-expect-error Testing invalid input
      expect(truncateSafe(null, 10)).toBe('');
    });

    it('handles very short max length', () => {
      expect(truncateSafe('hello', 2)).toBe('..');
    });
  });

  describe('normalizeString', () => {
    it('removes control characters', () => {
      expect(normalizeString('hello\x00world')).toBe('hello world');
      expect(normalizeString('test\x1Fvalue')).toBe('test value');
    });

    it('normalizes whitespace', () => {
      expect(normalizeString('  hello   world  ')).toBe('hello world');
    });

    it('handles non-string input', () => {
      // @ts-expect-error Testing invalid input
      expect(normalizeString(null)).toBe('');
    });
  });
});
