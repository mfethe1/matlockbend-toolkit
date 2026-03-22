/**
 * JiraFlow TypeScript SDK
 * 
 * Official TypeScript/JavaScript SDK for the JiraFlow API.
 * 
 * @example
 * ```typescript
 * import { JiraFlowClient } from 'jiraflow';
 * 
 * const client = new JiraFlowClient({ apiKey: 'your-api-key' });
 * 
 * // Triage a ticket
 * const result = await client.triage.analyze('PROJ-123');
 * console.log(`Score: ${result.overallScore}`);
 * 
 * // Dispatch an agent
 * const run = await client.agents.dispatch('PROJ-123');
 * console.log(`Agent run started: ${run.id}`);
 * ```
 */

export interface JiraFlowConfig {
  apiKey: string;
  baseUrl?: string;
  timeout?: number;
}

export interface TriageResult {
  ticketId: string;
  overallScore: number;
  complexity: {
    level: 'low' | 'medium' | 'high';
    score: number;
    factors: string[];
  };
  automationReadiness: {
    ready: boolean;
    score: number;
    blockers: string[];
  };
  riskAssessment?: {
    level: string;
    factors: string[];
  };
  recommendations: string[];
  estimatedEffort?: string;
}

export interface AgentRun {
  id: string;
  ticketId: string;
  status: 'queued' | 'running' | 'completed' | 'failed' | 'cancelled';
  prUrl?: string;
  prNumber?: number;
  repository?: string;
  branch?: string;
  filesChanged: number;
  linesAdded: number;
  linesRemoved: number;
  startedAt?: string;
  completedAt?: string;
  error?: string;
}

export interface Ticket {
  id: string;
  key: string;
  summary: string;
  description?: string;
  status?: string;
  priority?: string;
  assignee?: string;
  reporter?: string;
  labels?: string[];
  createdAt?: string;
  updatedAt?: string;
}

export interface BatchJob {
  jobId: string;
  status: 'pending' | 'running' | 'paused' | 'completed' | 'failed' | 'cancelled';
  totalItems: number;
  processedItems: number;
  successfulItems: number;
  failedItems: number;
  progressPercent: number;
}

export class JiraFlowError extends Error {
  code: string;
  statusCode?: number;

  constructor(message: string, code: string, statusCode?: number) {
    super(message);
    this.name = 'JiraFlowError';
    this.code = code;
    this.statusCode = statusCode;
  }
}

export class AuthenticationError extends JiraFlowError {
  constructor(message = 'Authentication failed') {
    super(message, 'authentication_error', 401);
    this.name = 'AuthenticationError';
  }
}

export class RateLimitError extends JiraFlowError {
  retryAfter: number;

  constructor(message = 'Rate limit exceeded', retryAfter = 60) {
    super(message, 'rate_limit_exceeded', 429);
    this.name = 'RateLimitError';
    this.retryAfter = retryAfter;
  }
}

export class ValidationError extends JiraFlowError {
  constructor(message = 'Validation error') {
    super(message, 'validation_error', 422);
    this.name = 'ValidationError';
  }
}

export class NotFoundError extends JiraFlowError {
  constructor(message = 'Resource not found') {
    super(message, 'not_found', 404);
    this.name = 'NotFoundError';
  }
}

class TriageAPI {
  constructor(private client: JiraFlowClient) {}

  async analyze(ticketId: string, options?: {
    summary?: string;
    description?: string;
  }): Promise<TriageResult> {
    return this.client.request<TriageResult>('POST', '/triage', {
      ticket_id: ticketId,
      ...options,
    });
  }

  async batch(options?: {
    limit?: number;
    concurrency?: number;
    dryRun?: boolean;
  }): Promise<BatchJob> {
    return this.client.request<BatchJob>('POST', '/batch/triage', {
      limit: options?.limit ?? 100,
      concurrency: options?.concurrency ?? 5,
      dry_run: options?.dryRun ?? false,
    });
  }
}

class AgentsAPI {
  constructor(private client: JiraFlowClient) {}

  async dispatch(ticketId: string, options?: {
    force?: boolean;
    model?: string;
  }): Promise<AgentRun> {
    return this.client.request<AgentRun>('POST', '/agents/dispatch', {
      ticket_id: ticketId,
      force: options?.force ?? false,
      model: options?.model,
    });
  }

  async get(runId: string): Promise<AgentRun> {
    return this.client.request<AgentRun>('GET', `/agents/runs/${runId}`);
  }

  async list(options?: {
    status?: string;
    limit?: number;
  }): Promise<AgentRun[]> {
    const params = new URLSearchParams();
    if (options?.status) params.set('status', options.status);
    if (options?.limit) params.set('limit', String(options.limit));
    
    return this.client.request<AgentRun[]>('GET', `/agents/runs?${params}`);
  }

  async cancel(runId: string): Promise<void> {
    await this.client.request('POST', `/agents/runs/${runId}/cancel`);
  }
}

class TicketsAPI {
  constructor(private client: JiraFlowClient) {}

  async get(ticketId: string): Promise<Ticket> {
    return this.client.request<Ticket>('GET', `/tickets/${ticketId}`);
  }

  async list(options?: {
    status?: string;
    priority?: string;
    assignee?: string;
    limit?: number;
    offset?: number;
  }): Promise<Ticket[]> {
    const params = new URLSearchParams();
    if (options?.status) params.set('status', options.status);
    if (options?.priority) params.set('priority', options.priority);
    if (options?.assignee) params.set('assignee', options.assignee);
    if (options?.limit) params.set('limit', String(options.limit));
    if (options?.offset) params.set('offset', String(options.offset));
    
    const response = await this.client.request<{ tickets: Ticket[] }>(
      'GET',
      `/tickets?${params}`
    );
    return response.tickets;
  }

  async update(ticketId: string, data: Partial<Ticket>): Promise<Ticket> {
    return this.client.request<Ticket>('PATCH', `/tickets/${ticketId}`, data);
  }
}

export class JiraFlowClient {
  private baseUrl: string;
  private apiKey: string;
  private timeout: number;

  public triage: TriageAPI;
  public agents: AgentsAPI;
  public tickets: TicketsAPI;

  constructor(config: JiraFlowConfig) {
    this.apiKey = config.apiKey;
    this.baseUrl = (config.baseUrl ?? 'https://api.jiraflow.dev').replace(/\/$/, '');
    this.timeout = config.timeout ?? 60000;

    this.triage = new TriageAPI(this);
    this.agents = new AgentsAPI(this);
    this.tickets = new TicketsAPI(this);
  }

  async request<T>(method: string, path: string, body?: unknown): Promise<T> {
    const url = `${this.baseUrl}/api/v1${path}`;
    
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), this.timeout);

    try {
      const response = await fetch(url, {
        method,
        headers: {
          'Authorization': `Bearer ${this.apiKey}`,
          'Content-Type': 'application/json',
          'User-Agent': 'jiraflow-typescript/1.0.0',
        },
        body: body ? JSON.stringify(body) : undefined,
        signal: controller.signal,
      });

      clearTimeout(timeoutId);

      if (response.status === 401) {
        throw new AuthenticationError('Invalid or expired API key');
      }

      if (response.status === 404) {
        throw new NotFoundError(`Resource not found: ${path}`);
      }

      if (response.status === 422) {
        const data = await response.json();
        throw new ValidationError(data.detail ?? 'Validation error');
      }

      if (response.status === 429) {
        const retryAfter = parseInt(response.headers.get('Retry-After') ?? '60');
        throw new RateLimitError(`Rate limit exceeded. Retry after ${retryAfter}s`, retryAfter);
      }

      if (!response.ok) {
        throw new JiraFlowError(
          `API error: ${response.statusText}`,
          'api_error',
          response.status
        );
      }

      return response.json();
    } catch (error) {
      clearTimeout(timeoutId);
      
      if (error instanceof JiraFlowError) {
        throw error;
      }
      
      if (error instanceof Error && error.name === 'AbortError') {
        throw new JiraFlowError('Request timeout', 'timeout');
      }
      
      throw new JiraFlowError(`Request failed: ${error}`, 'network_error');
    }
  }
}

export default JiraFlowClient;
