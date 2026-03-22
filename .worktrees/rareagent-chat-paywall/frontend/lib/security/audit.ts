/**
 * @fileoverview Security Audit Logging
 *
 * Provides comprehensive security event logging for compliance,
 * incident response, and security monitoring. Captures authentication,
 * authorization, and sensitive operations.
 *
 * @module lib/security/audit
 *
 * @example
 * import { securityAudit, AuditEventType } from '@/lib/security/audit';
 *
 * // Log a login event
 * securityAudit.log({
 *   type: AuditEventType.LOGIN_SUCCESS,
 *   userId: user.id,
 *   details: { method: 'sso', provider: 'google' },
 * });
 *
 * // Query recent events
 * const events = securityAudit.query({ userId: 'user123', limit: 100 });
 */

// ============================================================================
// Types
// ============================================================================

/**
 * Security audit event types following OWASP logging guidelines.
 */
export enum AuditEventType {
  // Authentication Events
  LOGIN_SUCCESS = 'auth.login.success',
  LOGIN_FAILURE = 'auth.login.failure',
  LOGOUT = 'auth.logout',
  PASSWORD_CHANGE = 'auth.password.change',
  PASSWORD_RESET_REQUEST = 'auth.password.reset_request',
  PASSWORD_RESET_COMPLETE = 'auth.password.reset_complete',
  MFA_ENABLED = 'auth.mfa.enabled',
  MFA_DISABLED = 'auth.mfa.disabled',
  MFA_CHALLENGE_SUCCESS = 'auth.mfa.challenge_success',
  MFA_CHALLENGE_FAILURE = 'auth.mfa.challenge_failure',
  SESSION_CREATED = 'auth.session.created',
  SESSION_EXPIRED = 'auth.session.expired',
  SESSION_REVOKED = 'auth.session.revoked',
  TOKEN_REFRESH = 'auth.token.refresh',
  TOKEN_REVOKED = 'auth.token.revoked',

  // Authorization Events
  ACCESS_GRANTED = 'authz.access.granted',
  ACCESS_DENIED = 'authz.access.denied',
  PERMISSION_GRANTED = 'authz.permission.granted',
  PERMISSION_REVOKED = 'authz.permission.revoked',
  ROLE_ASSIGNED = 'authz.role.assigned',
  ROLE_REMOVED = 'authz.role.removed',

  // Data Access Events
  DATA_READ = 'data.read',
  DATA_CREATE = 'data.create',
  DATA_UPDATE = 'data.update',
  DATA_DELETE = 'data.delete',
  DATA_EXPORT = 'data.export',
  DATA_IMPORT = 'data.import',
  SENSITIVE_DATA_ACCESS = 'data.sensitive.access',

  // Administrative Events
  USER_CREATED = 'admin.user.created',
  USER_DELETED = 'admin.user.deleted',
  USER_MODIFIED = 'admin.user.modified',
  USER_SUSPENDED = 'admin.user.suspended',
  USER_REACTIVATED = 'admin.user.reactivated',
  SETTINGS_CHANGED = 'admin.settings.changed',
  CONFIG_CHANGED = 'admin.config.changed',
  BACKUP_CREATED = 'admin.backup.created',
  BACKUP_RESTORED = 'admin.backup.restored',

  // Security Events
  SECURITY_ALERT = 'security.alert',
  SUSPICIOUS_ACTIVITY = 'security.suspicious',
  RATE_LIMIT_EXCEEDED = 'security.rate_limit',
  CSRF_VIOLATION = 'security.csrf_violation',
  XSS_ATTEMPT = 'security.xss_attempt',
  INJECTION_ATTEMPT = 'security.injection_attempt',
  BRUTE_FORCE_DETECTED = 'security.brute_force',
  IP_BLOCKED = 'security.ip_blocked',
  IP_UNBLOCKED = 'security.ip_unblocked',

  // API Events
  API_KEY_CREATED = 'api.key.created',
  API_KEY_REVOKED = 'api.key.revoked',
  API_KEY_USED = 'api.key.used',
  WEBHOOK_SENT = 'api.webhook.sent',
  WEBHOOK_FAILED = 'api.webhook.failed',

  // Compliance Events
  CONSENT_GIVEN = 'compliance.consent.given',
  CONSENT_WITHDRAWN = 'compliance.consent.withdrawn',
  DATA_RETENTION_APPLIED = 'compliance.retention.applied',
  DATA_DELETION_REQUESTED = 'compliance.deletion.requested',
  DATA_DELETION_COMPLETED = 'compliance.deletion.completed',
  PRIVACY_POLICY_ACCEPTED = 'compliance.privacy.accepted',
  AUDIT_LOG_EXPORTED = 'compliance.audit.exported',
}

/**
 * Severity levels for audit events.
 */
export enum AuditSeverity {
  DEBUG = 'debug',
  INFO = 'info',
  WARNING = 'warning',
  ERROR = 'error',
  CRITICAL = 'critical',
}

/**
 * Outcome of an audited action.
 */
export enum AuditOutcome {
  SUCCESS = 'success',
  FAILURE = 'failure',
  BLOCKED = 'blocked',
  PARTIAL = 'partial',
}

/**
 * Audit event record.
 */
export interface AuditEvent {
  /** Unique event ID */
  id: string;
  /** ISO timestamp */
  timestamp: string;
  /** Event type */
  type: AuditEventType;
  /** Severity level */
  severity: AuditSeverity;
  /** Action outcome */
  outcome: AuditOutcome;
  /** User who performed the action */
  userId?: string;
  /** Session ID if applicable */
  sessionId?: string;
  /** IP address */
  ipAddress?: string;
  /** User agent string */
  userAgent?: string;
  /** Resource being accessed/modified */
  resource?: {
    type: string;
    id?: string;
    name?: string;
  };
  /** Action-specific details */
  details?: Record<string, unknown>;
  /** Error information if action failed */
  error?: {
    code: string;
    message: string;
  };
  /** Request metadata */
  request?: {
    method?: string;
    path?: string;
    origin?: string;
  };
  /** Duration in milliseconds */
  durationMs?: number;
  /** Tags for categorization */
  tags?: string[];
}

/**
 * Options for creating an audit event.
 */
export interface AuditEventOptions {
  type: AuditEventType;
  outcome?: AuditOutcome;
  severity?: AuditSeverity;
  userId?: string;
  sessionId?: string;
  ipAddress?: string;
  userAgent?: string;
  resource?: AuditEvent['resource'];
  details?: Record<string, unknown>;
  error?: AuditEvent['error'];
  request?: AuditEvent['request'];
  durationMs?: number;
  tags?: string[];
}

/**
 * Query options for retrieving audit events.
 */
export interface AuditQueryOptions {
  userId?: string;
  sessionId?: string;
  type?: AuditEventType | AuditEventType[];
  severity?: AuditSeverity | AuditSeverity[];
  outcome?: AuditOutcome | AuditOutcome[];
  startTime?: Date | string;
  endTime?: Date | string;
  ipAddress?: string;
  resourceType?: string;
  resourceId?: string;
  tags?: string[];
  limit?: number;
  offset?: number;
}

/**
 * Audit log transport interface.
 */
export interface AuditTransport {
  name: string;
  log: (event: AuditEvent) => Promise<void>;
  query?: (options: AuditQueryOptions) => Promise<AuditEvent[]>;
  flush?: () => Promise<void>;
}

// ============================================================================
// Default Severity Mapping
// ============================================================================

const DEFAULT_SEVERITY: Partial<Record<AuditEventType, AuditSeverity>> = {
  [AuditEventType.LOGIN_FAILURE]: AuditSeverity.WARNING,
  [AuditEventType.ACCESS_DENIED]: AuditSeverity.WARNING,
  [AuditEventType.SECURITY_ALERT]: AuditSeverity.ERROR,
  [AuditEventType.SUSPICIOUS_ACTIVITY]: AuditSeverity.WARNING,
  [AuditEventType.RATE_LIMIT_EXCEEDED]: AuditSeverity.WARNING,
  [AuditEventType.CSRF_VIOLATION]: AuditSeverity.ERROR,
  [AuditEventType.XSS_ATTEMPT]: AuditSeverity.ERROR,
  [AuditEventType.INJECTION_ATTEMPT]: AuditSeverity.CRITICAL,
  [AuditEventType.BRUTE_FORCE_DETECTED]: AuditSeverity.ERROR,
  [AuditEventType.IP_BLOCKED]: AuditSeverity.WARNING,
  [AuditEventType.MFA_CHALLENGE_FAILURE]: AuditSeverity.WARNING,
};

// ============================================================================
// Security Audit Logger
// ============================================================================

/**
 * Security audit logger with pluggable transports.
 */
export class SecurityAuditLogger {
  private transports: AuditTransport[] = [];
  private buffer: AuditEvent[] = [];
  private bufferSize: number;
  private flushInterval: ReturnType<typeof setInterval> | null = null;
  private enabled: boolean;

  constructor(options: { bufferSize?: number; flushIntervalMs?: number; enabled?: boolean } = {}) {
    this.bufferSize = options.bufferSize ?? 100;
    this.enabled = options.enabled ?? true;

    if (options.flushIntervalMs && typeof window !== 'undefined') {
      this.flushInterval = setInterval(() => this.flush(), options.flushIntervalMs);
    }
  }

  /**
   * Add a transport for audit events.
   */
  addTransport(transport: AuditTransport): void {
    this.transports.push(transport);
  }

  /**
   * Remove a transport.
   */
  removeTransport(name: string): void {
    this.transports = this.transports.filter((t) => t.name !== name);
  }

  /**
   * Log a security audit event.
   */
  async log(options: AuditEventOptions): Promise<AuditEvent> {
    const event: AuditEvent = {
      id: generateEventId(),
      timestamp: new Date().toISOString(),
      type: options.type,
      severity: options.severity ?? DEFAULT_SEVERITY[options.type] ?? AuditSeverity.INFO,
      outcome: options.outcome ?? AuditOutcome.SUCCESS,
      userId: options.userId,
      sessionId: options.sessionId,
      ipAddress: options.ipAddress,
      userAgent: options.userAgent,
      resource: options.resource,
      details: sanitizeDetails(options.details),
      error: options.error,
      request: options.request,
      durationMs: options.durationMs,
      tags: options.tags,
    };

    if (!this.enabled) {
      return event;
    }

    // Add to buffer
    this.buffer.push(event);

    // Flush if buffer is full
    if (this.buffer.length >= this.bufferSize) {
      await this.flush();
    }

    // For critical events, flush immediately
    if (event.severity === AuditSeverity.CRITICAL) {
      await this.flush();
    }

    return event;
  }

  /**
   * Flush buffered events to transports.
   */
  async flush(): Promise<void> {
    if (this.buffer.length === 0) {
      return;
    }

    const events = [...this.buffer];
    this.buffer = [];

    await Promise.all(
      this.transports.map(async (transport) => {
        try {
          for (const event of events) {
            await transport.log(event);
          }
          if (transport.flush) {
            await transport.flush();
          }
        } catch (error) {
          console.error(`Audit transport '${transport.name}' failed:`, error);
        }
      })
    );
  }

  /**
   * Query audit events (if supported by transports).
   */
  async query(options: AuditQueryOptions): Promise<AuditEvent[]> {
    const results: AuditEvent[] = [];

    for (const transport of this.transports) {
      if (transport.query) {
        try {
          const events = await transport.query(options);
          results.push(...events);
        } catch (error) {
          console.error(`Audit query failed for '${transport.name}':`, error);
        }
      }
    }

    // Sort by timestamp descending
    results.sort((a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime());

    // Apply limit
    if (options.limit) {
      return results.slice(options.offset ?? 0, (options.offset ?? 0) + options.limit);
    }

    return results;
  }

  /**
   * Clean up resources.
   */
  destroy(): void {
    if (this.flushInterval) {
      clearInterval(this.flushInterval);
    }
    this.flush();
  }
}

// ============================================================================
// Utility Functions
// ============================================================================

/**
 * Generate a unique event ID.
 */
function generateEventId(): string {
  const timestamp = Date.now().toString(36);
  const random = Math.random().toString(36).slice(2, 10);
  return `aud_${timestamp}_${random}`;
}

/**
 * Sanitize event details to prevent sensitive data leakage.
 */
function sanitizeDetails(details?: Record<string, unknown>): Record<string, unknown> | undefined {
  if (!details) return undefined;

  const sensitiveKeys = ['password', 'token', 'secret', 'key', 'credential', 'auth'];
  const sanitized = { ...details };

  for (const key of Object.keys(sanitized)) {
    if (sensitiveKeys.some((sk) => key.toLowerCase().includes(sk))) {
      sanitized[key] = '[REDACTED]';
    }
  }

  return sanitized;
}

// ============================================================================
// Built-in Transports
// ============================================================================

/**
 * Console transport for development.
 */
export const consoleTransport: AuditTransport = {
  name: 'console',
  log: async (event) => {
    const level =
      event.severity === AuditSeverity.CRITICAL || event.severity === AuditSeverity.ERROR
        ? 'error'
        : event.severity === AuditSeverity.WARNING
          ? 'warn'
          : 'info';

    console[level](
      `[AUDIT] ${event.timestamp} ${event.type} (${event.outcome})`,
      event.userId ? `user=${event.userId}` : '',
      event.details || ''
    );
  },
};

/**
 * Local storage transport for client-side caching.
 */
export function createLocalStorageTransport(options: {
  key?: string;
  maxEvents?: number;
}): AuditTransport {
  const key = options.key ?? '__security_audit_log__';
  const maxEvents = options.maxEvents ?? 1000;

  return {
    name: 'localStorage',
    log: async (event) => {
      if (typeof window === 'undefined') return;

      try {
        const existing = JSON.parse(localStorage.getItem(key) || '[]');
        existing.push(event);

        // Trim to max size
        while (existing.length > maxEvents) {
          existing.shift();
        }

        localStorage.setItem(key, JSON.stringify(existing));
      } catch {
        // Storage might be full or disabled
      }
    },
    query: async (options) => {
      if (typeof window === 'undefined') return [];

      try {
        const events: AuditEvent[] = JSON.parse(localStorage.getItem(key) || '[]');
        return filterEvents(events, options);
      } catch {
        return [];
      }
    },
  };
}

/**
 * API transport for sending events to a backend.
 */
export function createApiTransport(options: {
  endpoint: string;
  headers?: Record<string, string>;
  batchSize?: number;
}): AuditTransport {
  const batch: AuditEvent[] = [];
  const batchSize = options.batchSize ?? 50;

  return {
    name: 'api',
    log: async (event) => {
      batch.push(event);

      if (batch.length >= batchSize) {
        await sendBatch();
      }
    },
    flush: async () => {
      if (batch.length > 0) {
        await sendBatch();
      }
    },
  };

  async function sendBatch() {
    const events = [...batch];
    batch.length = 0;

    try {
      await fetch(options.endpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...options.headers,
        },
        body: JSON.stringify({ events }),
      });
    } catch (error) {
      // Re-add events to batch on failure
      batch.push(...events);
      throw error;
    }
  }
}

/**
 * Filter events based on query options.
 */
function filterEvents(events: AuditEvent[], options: AuditQueryOptions): AuditEvent[] {
  return events.filter((event) => {
    if (options.userId && event.userId !== options.userId) return false;
    if (options.sessionId && event.sessionId !== options.sessionId) return false;

    if (options.type) {
      const types = Array.isArray(options.type) ? options.type : [options.type];
      if (!types.includes(event.type)) return false;
    }

    if (options.severity) {
      const severities = Array.isArray(options.severity) ? options.severity : [options.severity];
      if (!severities.includes(event.severity)) return false;
    }

    if (options.outcome) {
      const outcomes = Array.isArray(options.outcome) ? options.outcome : [options.outcome];
      if (!outcomes.includes(event.outcome)) return false;
    }

    if (options.startTime) {
      const start = new Date(options.startTime).getTime();
      if (new Date(event.timestamp).getTime() < start) return false;
    }

    if (options.endTime) {
      const end = new Date(options.endTime).getTime();
      if (new Date(event.timestamp).getTime() > end) return false;
    }

    if (options.ipAddress && event.ipAddress !== options.ipAddress) return false;
    if (options.resourceType && event.resource?.type !== options.resourceType) return false;
    if (options.resourceId && event.resource?.id !== options.resourceId) return false;

    if (options.tags && options.tags.length > 0) {
      if (!event.tags || !options.tags.some((t) => event.tags!.includes(t))) return false;
    }

    return true;
  });
}

// ============================================================================
// Default Instance
// ============================================================================

/**
 * Default security audit logger instance.
 */
export const securityAudit = new SecurityAuditLogger({
  bufferSize: 50,
  flushIntervalMs: 30000, // 30 seconds
});

// Add console transport in development
if (process.env.NODE_ENV === 'development') {
  securityAudit.addTransport(consoleTransport);
}

// ============================================================================
// Convenience Functions
// ============================================================================

/**
 * Log a login success event.
 */
export function logLoginSuccess(
  userId: string,
  details?: { method?: string; provider?: string; ipAddress?: string; userAgent?: string }
): Promise<AuditEvent> {
  return securityAudit.log({
    type: AuditEventType.LOGIN_SUCCESS,
    userId,
    ipAddress: details?.ipAddress,
    userAgent: details?.userAgent,
    details: { method: details?.method, provider: details?.provider },
  });
}

/**
 * Log a login failure event.
 */
export function logLoginFailure(
  details: { email?: string; reason: string; ipAddress?: string; userAgent?: string }
): Promise<AuditEvent> {
  return securityAudit.log({
    type: AuditEventType.LOGIN_FAILURE,
    outcome: AuditOutcome.FAILURE,
    ipAddress: details.ipAddress,
    userAgent: details.userAgent,
    details: { email: details.email, reason: details.reason },
  });
}

/**
 * Log an access denied event.
 */
export function logAccessDenied(
  userId: string,
  resource: { type: string; id?: string },
  reason: string
): Promise<AuditEvent> {
  return securityAudit.log({
    type: AuditEventType.ACCESS_DENIED,
    outcome: AuditOutcome.BLOCKED,
    userId,
    resource,
    details: { reason },
  });
}

/**
 * Log a security alert.
 */
export function logSecurityAlert(
  alertType: string,
  details: Record<string, unknown>,
  severity: AuditSeverity = AuditSeverity.ERROR
): Promise<AuditEvent> {
  return securityAudit.log({
    type: AuditEventType.SECURITY_ALERT,
    severity,
    details: { alertType, ...details },
  });
}

/**
 * Log sensitive data access.
 */
export function logSensitiveDataAccess(
  userId: string,
  resource: { type: string; id?: string; name?: string },
  action: 'read' | 'export' | 'modify'
): Promise<AuditEvent> {
  return securityAudit.log({
    type: AuditEventType.SENSITIVE_DATA_ACCESS,
    userId,
    resource,
    details: { action },
    tags: ['pii', 'sensitive'],
  });
}
