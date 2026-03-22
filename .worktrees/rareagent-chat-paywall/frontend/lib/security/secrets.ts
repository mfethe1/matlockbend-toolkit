/**
 * @fileoverview Secrets Management Utilities
 *
 * Provides secure handling of sensitive data including API keys, tokens,
 * and credentials. Ensures secrets are properly protected and never exposed
 * in logs, errors, or client-side code.
 *
 * @module lib/security/secrets
 *
 * @example
 * import { SecretValue, maskSecret, validateSecretFormat } from '@/lib/security/secrets';
 *
 * // Create a masked secret
 * const apiKey = SecretValue.from(process.env.API_KEY);
 * console.log(apiKey.toString()); // Outputs: "[REDACTED]"
 * console.log(apiKey.expose()); // Returns actual value (use carefully)
 */

// ============================================================================
// Types
// ============================================================================

export type SecretType =
  | 'api_key'
  | 'jwt'
  | 'password'
  | 'oauth_token'
  | 'encryption_key'
  | 'webhook_secret'
  | 'database_url'
  | 'unknown';

export interface SecretMetadata {
  type: SecretType;
  name?: string;
  createdAt: number;
  expiresAt?: number;
  source?: string;
}

export interface SecretValidationResult {
  valid: boolean;
  type: SecretType;
  warnings: string[];
  errors: string[];
}

// ============================================================================
// SecretValue Class
// ============================================================================

/**
 * Wrapper class for sensitive values that prevents accidental exposure.
 * The value is never exposed through toString(), JSON.stringify(), or logging.
 *
 * @example
 * const secret = SecretValue.from(process.env.API_KEY);
 *
 * // Safe - shows [REDACTED]
 * console.log(secret);
 * console.log(`Key: ${secret}`);
 * console.log(JSON.stringify({ key: secret }));
 *
 * // When you actually need the value
 * const value = secret.expose();
 */
export class SecretValue {
  private readonly value: string;
  private readonly metadata: SecretMetadata;

  private constructor(value: string, metadata: Partial<SecretMetadata> = {}) {
    this.value = value;
    this.metadata = {
      type: metadata.type ?? detectSecretType(value),
      name: metadata.name,
      createdAt: metadata.createdAt ?? Date.now(),
      expiresAt: metadata.expiresAt,
      source: metadata.source,
    };

    // Freeze to prevent modification
    Object.freeze(this);
  }

  /**
   * Create a SecretValue from a string.
   */
  static from(value: string | undefined | null, metadata?: Partial<SecretMetadata>): SecretValue {
    if (value == null || value === '') {
      throw new Error('Cannot create SecretValue from empty value');
    }
    return new SecretValue(value, metadata);
  }

  /**
   * Create a SecretValue, returning null if empty.
   */
  static fromOptional(
    value: string | undefined | null,
    metadata?: Partial<SecretMetadata>
  ): SecretValue | null {
    if (value == null || value === '') {
      return null;
    }
    return new SecretValue(value, metadata);
  }

  /**
   * Expose the actual secret value.
   * Use sparingly and only when absolutely necessary.
   */
  expose(): string {
    return this.value;
  }

  /**
   * Get secret metadata without exposing the value.
   */
  getMetadata(): Readonly<SecretMetadata> {
    return { ...this.metadata };
  }

  /**
   * Check if the secret has expired.
   */
  isExpired(): boolean {
    if (!this.metadata.expiresAt) {
      return false;
    }
    return Date.now() > this.metadata.expiresAt;
  }

  /**
   * Get the length of the secret without exposing it.
   */
  get length(): number {
    return this.value.length;
  }

  /**
   * Get a masked preview of the secret (e.g., "sk_live_...abc123").
   */
  preview(showChars: number = 4): string {
    if (this.value.length <= showChars * 2) {
      return '[REDACTED]';
    }
    const prefix = this.value.slice(0, showChars);
    const suffix = this.value.slice(-showChars);
    return `${prefix}...${suffix}`;
  }

  /**
   * Override toString to prevent accidental exposure.
   */
  toString(): string {
    return '[REDACTED]';
  }

  /**
   * Override toJSON to prevent exposure in JSON.stringify.
   */
  toJSON(): string {
    return '[REDACTED]';
  }

  /**
   * Override valueOf to prevent exposure.
   */
  valueOf(): string {
    return '[REDACTED]';
  }

  /**
   * Custom inspect for Node.js console.
   */
  [Symbol.for('nodejs.util.inspect.custom')](): string {
    return `SecretValue { type: ${this.metadata.type}, preview: ${this.preview()} }`;
  }
}

// ============================================================================
// Secret Detection
// ============================================================================

/**
 * Patterns for detecting secret types
 */
const SECRET_PATTERNS: Record<SecretType, RegExp[]> = {
  api_key: [
    /^sk_live_[a-zA-Z0-9]+$/,       // Stripe live key
    /^sk_test_[a-zA-Z0-9]+$/,       // Stripe test key
    /^pk_live_[a-zA-Z0-9]+$/,       // Stripe public live key
    /^pk_test_[a-zA-Z0-9]+$/,       // Stripe public test key
    /^[a-zA-Z0-9]{32,64}$/,         // Generic API key
    /^AKIA[0-9A-Z]{16}$/,           // AWS Access Key
  ],
  jwt: [
    /^eyJ[a-zA-Z0-9_-]+\.eyJ[a-zA-Z0-9_-]+\.[a-zA-Z0-9_-]+$/,  // JWT format
  ],
  password: [
    // No specific pattern - detected by context
  ],
  oauth_token: [
    /^ya29\.[a-zA-Z0-9_-]+$/,       // Google OAuth
    /^gho_[a-zA-Z0-9]+$/,          // GitHub OAuth
    /^ghp_[a-zA-Z0-9]+$/,          // GitHub PAT
  ],
  encryption_key: [
    /^[a-f0-9]{64}$/i,              // 256-bit hex key
    /^[a-f0-9]{32}$/i,              // 128-bit hex key
    /^[A-Za-z0-9+/]{43}=$/,         // Base64 256-bit
  ],
  webhook_secret: [
    /^whsec_[a-zA-Z0-9]+$/,         // Stripe webhook secret
  ],
  database_url: [
    /^(postgres|mysql|mongodb):\/\//,
  ],
  unknown: [],
};

/**
 * Detect the type of a secret based on its format.
 */
export function detectSecretType(value: string): SecretType {
  for (const [type, patterns] of Object.entries(SECRET_PATTERNS)) {
    for (const pattern of patterns) {
      if (pattern.test(value)) {
        return type as SecretType;
      }
    }
  }
  return 'unknown';
}

// ============================================================================
// Secret Validation
// ============================================================================

/**
 * Validate a secret value for common issues.
 */
export function validateSecret(value: string, expectedType?: SecretType): SecretValidationResult {
  const detectedType = detectSecretType(value);
  const warnings: string[] = [];
  const errors: string[] = [];

  // Check for empty or whitespace
  if (!value || value.trim() !== value) {
    errors.push('Secret contains leading/trailing whitespace');
  }

  // Check for common placeholder values
  const placeholders = [
    'your-api-key-here',
    'xxx',
    'placeholder',
    'changeme',
    'secret',
    'password',
    'test',
    'demo',
  ];
  if (placeholders.some((p) => value.toLowerCase().includes(p))) {
    warnings.push('Secret appears to contain a placeholder value');
  }

  // Check minimum length
  if (value.length < 16) {
    warnings.push('Secret is shorter than recommended minimum (16 characters)');
  }

  // Check entropy (simple check)
  const uniqueChars = new Set(value).size;
  if (uniqueChars < value.length * 0.4) {
    warnings.push('Secret has low entropy (many repeated characters)');
  }

  // Type mismatch warning
  if (expectedType && expectedType !== 'unknown' && detectedType !== expectedType) {
    warnings.push(
      `Secret format doesn't match expected type '${expectedType}' (detected: '${detectedType}')`
    );
  }

  // Check for test/development indicators in production
  if (process.env.NODE_ENV === 'production') {
    if (value.includes('test') || value.includes('_test_') || value.includes('sandbox')) {
      warnings.push('Secret appears to be a test/sandbox key in production');
    }
  }

  return {
    valid: errors.length === 0,
    type: detectedType,
    warnings,
    errors,
  };
}

// ============================================================================
// Secret Masking
// ============================================================================

/**
 * Mask a secret value for safe display.
 *
 * @param value - The secret to mask
 * @param options - Masking options
 * @returns Masked string
 */
export function maskSecret(
  value: string,
  options: {
    showStart?: number;
    showEnd?: number;
    maskChar?: string;
    minMaskLength?: number;
  } = {}
): string {
  const { showStart = 4, showEnd = 4, maskChar = '*', minMaskLength = 8 } = options;

  if (!value) {
    return '';
  }

  // For short values, mask entirely
  if (value.length <= showStart + showEnd + minMaskLength) {
    return maskChar.repeat(Math.max(value.length, minMaskLength));
  }

  const start = value.slice(0, showStart);
  const end = value.slice(-showEnd);
  const maskLength = value.length - showStart - showEnd;

  return `${start}${maskChar.repeat(maskLength)}${end}`;
}

/**
 * Mask secrets in a string (for logging/error messages).
 *
 * @param text - Text that may contain secrets
 * @returns Text with secrets masked
 */
export function maskSecretsInText(text: string): string {
  let result = text;

  // Mask JWT tokens
  result = result.replace(
    /eyJ[a-zA-Z0-9_-]+\.eyJ[a-zA-Z0-9_-]+\.[a-zA-Z0-9_-]+/g,
    '[JWT_REDACTED]'
  );

  // Mask API keys with common prefixes
  result = result.replace(
    /\b(sk_live_|sk_test_|pk_live_|pk_test_|ghp_|gho_|whsec_)[a-zA-Z0-9]+/g,
    (match) => {
      const prefix = match.match(/^[a-z_]+/)?.[0] || '';
      return `${prefix}[REDACTED]`;
    }
  );

  // Mask AWS keys
  result = result.replace(/AKIA[0-9A-Z]{16}/g, 'AKIA[REDACTED]');

  // Mask database URLs
  result = result.replace(
    /(postgres|mysql|mongodb):\/\/[^:]+:[^@]+@/g,
    (match) => {
      const protocol = match.match(/^[a-z]+/)?.[0];
      return `${protocol}://[CREDENTIALS_REDACTED]@`;
    }
  );

  // Mask Bearer tokens
  result = result.replace(
    /Bearer\s+[a-zA-Z0-9._-]+/gi,
    'Bearer [TOKEN_REDACTED]'
  );

  // Mask Authorization headers
  result = result.replace(
    /Authorization:\s*[^\s"']+/gi,
    'Authorization: [REDACTED]'
  );

  return result;
}

// ============================================================================
// Secure Environment Variables
// ============================================================================

/**
 * Get an environment variable as a SecretValue.
 * Throws if the variable is not set.
 */
export function getSecretEnv(name: string, metadata?: Partial<SecretMetadata>): SecretValue {
  const value = process.env[name];
  if (!value) {
    throw new Error(`Required secret environment variable '${name}' is not set`);
  }
  return SecretValue.from(value, { ...metadata, name, source: 'env' });
}

/**
 * Get an optional environment variable as a SecretValue.
 * Returns null if not set.
 */
export function getOptionalSecretEnv(
  name: string,
  metadata?: Partial<SecretMetadata>
): SecretValue | null {
  const value = process.env[name];
  if (!value) {
    return null;
  }
  return SecretValue.from(value, { ...metadata, name, source: 'env' });
}

/**
 * Check if running on client-side.
 */
function isClient(): boolean {
  return typeof window !== 'undefined';
}

/**
 * Verify that a secret is not exposed to the client.
 * Throws if called on the client side.
 */
export function assertServerOnly(secretName: string): void {
  if (isClient()) {
    throw new Error(
      `Security Error: Secret '${secretName}' must not be accessed on the client side`
    );
  }
}

// ============================================================================
// Secret Comparison (Timing-Safe)
// ============================================================================

/**
 * Compare two secrets in constant time to prevent timing attacks.
 */
export function compareSecrets(a: string | SecretValue, b: string | SecretValue): boolean {
  const aValue = a instanceof SecretValue ? a.expose() : a;
  const bValue = b instanceof SecretValue ? b.expose() : b;

  if (aValue.length !== bValue.length) {
    return false;
  }

  let result = 0;
  for (let i = 0; i < aValue.length; i++) {
    result |= aValue.charCodeAt(i) ^ bValue.charCodeAt(i);
  }

  return result === 0;
}

// ============================================================================
// Secret Rotation Helpers
// ============================================================================

/**
 * Check if a secret needs rotation based on age.
 */
export function needsRotation(
  secret: SecretValue,
  maxAgeMs: number = 90 * 24 * 60 * 60 * 1000 // 90 days default
): boolean {
  const metadata = secret.getMetadata();
  const age = Date.now() - metadata.createdAt;
  return age > maxAgeMs || secret.isExpired();
}

/**
 * Create a secret rotation schedule.
 */
export interface RotationSchedule {
  secretName: string;
  currentSecret: SecretValue;
  rotateBy: Date;
  isOverdue: boolean;
  daysTillRotation: number;
}

export function createRotationSchedule(
  secrets: Record<string, SecretValue>,
  maxAgeDays: number = 90
): RotationSchedule[] {
  const maxAgeMs = maxAgeDays * 24 * 60 * 60 * 1000;

  return Object.entries(secrets).map(([name, secret]) => {
    const metadata = secret.getMetadata();
    const rotateBy = new Date(metadata.createdAt + maxAgeMs);
    const now = Date.now();
    const daysTillRotation = Math.ceil((rotateBy.getTime() - now) / (24 * 60 * 60 * 1000));

    return {
      secretName: name,
      currentSecret: secret,
      rotateBy,
      isOverdue: daysTillRotation < 0,
      daysTillRotation: Math.max(0, daysTillRotation),
    };
  });
}
