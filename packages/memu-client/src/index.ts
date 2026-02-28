import axios, { AxiosInstance } from 'axios';

export interface MemUConfig {
  baseUrl: string;
  apiKey: string;
  namespace?: string;
  debug?: boolean;
}

export interface Memory {
  key: string;
  content: string;
  agentId: string;
  namespace?: string;
  embedding?: number[];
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
      return res.status === 200 && res.data.ok === true;
    } catch (error) {
      if (this.config.debug) console.error('MemU health check failed:', error);
      return false;
    }
  }

  async search(query: string, agentId?: string, limit: number = 5): Promise<Memory[]> {
    try {
      const payload: any = { query: query, limit };
      if (agentId) payload.agent_id = agentId;
      if (this.config.namespace) payload.namespace = this.config.namespace;

      const res = await this.client.post('/api/v1/memu/search', payload);
      return res.data.results || [];
    } catch (error) {
      if (this.config.debug) console.error('MemU search failed:', error);
      throw error;
    }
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
      return res.data.results || [];
    } catch (error) {
      if (this.config.debug) console.error('MemU recent failed:', error);
      throw error;
    }
  }
}
