import axios, { AxiosInstance } from 'axios';

export interface MemUConfig {
  baseUrl: string;
  apiKey: string;
  namespace?: string;
  debug?: boolean;
}

export interface Memory {
  id?: string;
  key?: string;
  content: string;
  agentId?: string;
  agent_id?: string;
  namespace?: string;
  metadata?: Record<string, unknown>;
  embedding?: number[];
  score?: number;
  createdAt?: string;
  updatedAt?: string;
}

export class MemUClient {
  private client: AxiosInstance;
  private config: MemUConfig;

  constructor(config: MemUConfig) {
    this.config = config;
    this.client = axios.create({
      baseURL: config.baseUrl,
      headers: {
        'Content-Type': 'application/json',
        'X-API-Key': config.apiKey, // Trying X-API-Key first based on audit
        'X-MemU-Key': config.apiKey // Also sending X-MemU-Key just in case
      },
      timeout: 10000,
    });
  }

  async health(): Promise<boolean> {
    try {
      const res = await this.client.get('/api/v1/memu/health');
      return res.status === 200 && (res.data.ok === true || res.data.status === 'healthy');
    } catch (error) {
      if (this.config.debug) console.error('MemU health check failed:', error);
      return false;
    }
  }

  async search(query: string, agentId?: string, limit: number = 5): Promise<Memory[]> {
    const payload: Record<string, unknown> = { query, limit };
    if (agentId) payload.agent_id = agentId;
    if (this.config.namespace) payload.namespace = this.config.namespace;

    try {
      const res = await this.client.post('/api/v1/memu/search', payload);
      return this.normalizeResults(res.data);
    } catch (error) {
      if (this.shouldFallback(error)) {
        try {
          const recallRes = await this.client.post('/api/v1/memu/search/recall', payload);
          return this.normalizeResults(recallRes.data);
        } catch (recallError) {
          if (this.config.debug) console.error('MemU recall fallback failed:', recallError);
        }

        try {
          const textRes = await this.client.post('/api/v1/memu/search-text', undefined, {
            params: { query, limit },
          });
          return this.normalizeResults(textRes.data);
        } catch (textError) {
          if (this.config.debug) console.error('MemU search-text fallback failed:', textError);
        }
      }

      if (this.config.debug) console.error('MemU search failed:', error);
      throw error;
    }
  }

  async searchRecall(query: string, agentId?: string, limit: number = 5): Promise<Memory[]> {
    const payload: Record<string, unknown> = { query, limit };
    if (agentId) payload.agent_id = agentId;
    if (this.config.namespace) payload.namespace = this.config.namespace;

    const res = await this.client.post('/api/v1/memu/search/recall', payload);
    return this.normalizeResults(res.data);
  }

  async add(agentId: string, key: string, content: string, namespace?: string): Promise<Memory> {
    try {
      const payload = {
        agent_id: agentId,
        key,
        content,
        namespace: namespace || this.config.namespace
      };
      const res = await this.client.post('/api/v1/memu/upsert', payload);
      return res.data;
    } catch (error) {
      if (this.config.debug) console.error('MemU add failed:', error);
      throw error;
    }
  }

  async recent(agentId?: string, limit: number = 10): Promise<Memory[]> {
    try {
      const params: any = { limit };
      if (agentId) params.agent_id = agentId;
      if (this.config.namespace) params.namespace = this.config.namespace;

      const res = await this.client.get('/api/v1/memu/recent', { params });
      return this.normalizeResults(res.data);
    } catch (error) {
      if (this.config.debug) console.error('MemU recent failed:', error);
      throw error;
    }
  }

  private normalizeResults(data: unknown): Memory[] {
    if (Array.isArray(data)) return data as Memory[];
    if (data && typeof data === 'object' && Array.isArray((data as { results?: unknown[] }).results)) {
      return (data as { results: Memory[] }).results;
    }
    return [];
  }

  private shouldFallback(error: unknown): boolean {
    if (!axios.isAxiosError(error)) return false;
    const status = error.response?.status;
    return status === 404 || status === 405 || status === 422;
  }
}
