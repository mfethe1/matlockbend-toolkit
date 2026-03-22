/**
 * @fileoverview Security Module Exports
 *
 * Re-exports security utilities for convenient imports.
 *
 * @module lib/security
 *
 * @example
 * import { RateLimiter, rateLimiters, escapeHtml, sanitizeUrl } from '@/lib/security';
 */

// Rate limiting
export {
  RateLimiter,
  RateLimitError,
  rateLimiters,
  withRateLimit,
  useRateLimit,
  type RateLimiterConfig,
} from './rate-limiter';

// Input sanitization
export {
  escapeHtml,
  sanitizeHtml,
  sanitizeUrl,
  sanitizeForAttribute,
  sanitizeFilename,
  sanitizeSearchQuery,
  parseJsonSafe,
  truncateSafe,
  normalizeString,
} from './input-validation';

// CSRF protection
export {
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
} from './csrf';

// Security headers
export {
  DEFAULT_CSP_DIRECTIVES,
  STRIPE_CSP_ADDITIONS,
  GOOGLE_ANALYTICS_CSP_ADDITIONS,
  DEFAULT_PERMISSIONS_POLICY,
  mergeCspDirectives,
  buildCspHeader,
  buildPermissionsPolicy,
  createSecurityHeaders,
  createDefaultSecurityHeaders,
  generateCspNonce,
  buildCspWithNonce,
  validateCspDirectives,
  type CspDirectives,
  type SecurityHeadersOptions,
} from './headers';

// Secrets management
export {
  SecretValue,
  detectSecretType,
  validateSecret,
  maskSecret,
  maskSecretsInText,
  getSecretEnv,
  getOptionalSecretEnv,
  assertServerOnly,
  compareSecrets,
  needsRotation,
  createRotationSchedule,
  type SecretType,
  type SecretMetadata,
  type SecretValidationResult,
  type RotationSchedule,
} from './secrets';

// Security audit logging
export {
  SecurityAuditLogger,
  AuditEventType,
  AuditSeverity,
  AuditOutcome,
  securityAudit,
  consoleTransport,
  createLocalStorageTransport,
  createApiTransport,
  logLoginSuccess,
  logLoginFailure,
  logAccessDenied,
  logSecurityAlert,
  logSensitiveDataAccess,
  type AuditEvent,
  type AuditEventOptions,
  type AuditQueryOptions,
  type AuditTransport,
} from './audit';

// Deep Security Module (Threat Detection, Compliance, Vulnerability, Incident Response)
export {
  // API Client
  securityApi,
  securityApiClient,
  // Query Keys
  securityKeys,
  // Threat Detection
  useThreatSummary,
  useThreatEvents,
  useThreatIndicators,
  useThreatIndicatorActions,
  useThreatRules,
  useUpdateThreatRule,
  useIpBlockActions,
  useAnomalyScore,
  // Compliance
  useComplianceControls,
  useUpdateControlStatus,
  useComplianceEvidence,
  useAddComplianceEvidence,
  useComplianceScore,
  useAllComplianceScores,
  useComplianceAssessments,
  useStartComplianceAssessment,
  useDataSubjectRequests,
  useDataSubjectRequestActions,
  useProcessingRecords,
  // Vulnerability Management
  useVulnerabilityMetrics,
  useVulnerabilities,
  useVulnerability,
  useUpdateVulnerabilityStatus,
  useAssets,
  useAssetActions,
  useScanProfiles,
  useScanJobs,
  useScanStatus,
  useStartScan,
  useRemediationTasks,
  useRemediationTaskActions,
  useCreateVulnerabilityException,
  // Incident Response
  useIncidentMetrics,
  useIncidents,
  useIncident,
  useIncidentActions,
  useIncidentTimeline,
  useAddTimelineEntry,
  useIncidentEvidence,
  useAddIncidentEvidence,
  useIncidentIndicators,
  useAddIncidentIndicator,
  useContainmentActions,
  useContainmentActionMutations,
  useIncidentPlaybooks,
  useGenerateIncidentReport,
  // Dashboard
  useSecurityDashboard,
  useSecurityOverview,
} from './deep';

// Deep Security Types
export type {
  // Threat Detection
  ThreatSeverity,
  ThreatCategory,
  ThreatIndicator,
  ThreatEvent,
  AnomalyScore,
  ThreatRule,
  ThreatSummary,
  // Compliance
  ComplianceFramework,
  ControlStatus,
  ComplianceEvidenceType,
  ComplianceControl,
  ComplianceEvidence as DeepComplianceEvidence,
  ComplianceAssessment,
  DataSubjectRequest,
  DataProcessingRecord,
  ComplianceScore,
  // Vulnerability Management
  VulnerabilitySeverity,
  VulnerabilityStatus,
  AssetType,
  Asset,
  CVSSScore,
  Vulnerability,
  ScanProfile,
  ScanJob,
  RemediationTask,
  VulnerabilityException,
  VulnerabilityMetrics,
  // Incident Response
  IncidentSeverity,
  IncidentStatus,
  IncidentCategory,
  IncidentEvidenceType,
  IncidentEvidence,
  TimelineEntry,
  IncidentIndicator,
  ContainmentAction,
  SecurityIncident,
  PlaybookStep,
  IncidentPlaybook,
  IncidentReport,
  IncidentMetrics,
  // API Responses
  ThreatResponse,
  ComplianceResponse,
  VulnerabilityResponse,
  IncidentResponse,
  SecurityDashboardResponse,
} from './deep';
