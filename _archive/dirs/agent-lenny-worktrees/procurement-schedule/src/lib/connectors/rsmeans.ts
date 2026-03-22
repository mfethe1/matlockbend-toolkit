/**
 * RSMeans / Gordian API Connector (STUB)
 * 
 * RSMeans does NOT offer a public API. Access requires:
 * 1. Enterprise subscription with Gordian
 * 2. Signed data license agreement (anti-resale clause)
 * 3. API credentials issued by Gordian sales team
 * 
 * Estimated cost: $10K-50K+/year for API access
 * 
 * This stub implements the interface so we can plug it in
 * when/if we get access. For now, our internal cost DB
 * + BLS price indexes serve the same purpose.
 * 
 * Gordian API (sandbox): https://dataapi-sb.gordian.com/swagger/ui/index.html
 * Gordian API (prod):    https://dataapi.gordian.com
 * Contact: Gordian sales team
 */

interface RSMeansItem {
  id: string;
  lineNumber: string;        // e.g., "03 30 53.40 0350"
  description: string;        // e.g., "Concrete, Ready Mix, 4000 PSI"
  unit: string;               // e.g., "C.Y."
  materialCost: number;
  laborCost: number;
  equipmentCost: number;
  totalCost: number;
  crewCode: string;           // e.g., "C-3"
  laborHours: number;
  lastUpdated: string;
  csiDivision: string;        // e.g., "03" for Concrete
}

interface RSMeansSearchResult {
  items: RSMeansItem[];
  totalCount: number;
  page: number;
  pageSize: number;
}

interface LocationFactor {
  zip: string;
  city: string;
  state: string;
  materialFactor: number;
  laborFactor: number;
  equipmentFactor: number;
  totalFactor: number;
}

export class RSMeansClient {
  private apiKey: string;
  private baseUrl: string;

  constructor() {
    this.apiKey = process.env.RSMEANS_API_KEY || "";
    this.baseUrl = process.env.RSMEANS_API_URL || "https://dataapi.gordian.com";
  }

  get isConfigured(): boolean {
    return !!this.apiKey;
  }

  /**
   * Search RSMeans cost data by description or line number.
   * REQUIRES: Gordian enterprise API license.
   */
  async search(
    query: string,
    opts?: { division?: string; page?: number; pageSize?: number }
  ): Promise<RSMeansSearchResult> {
    if (!this.isConfigured) {
      return {
        items: [],
        totalCount: 0,
        page: 1,
        pageSize: 20,
      };
    }

    const params = new URLSearchParams({
      q: query,
      page: String(opts?.page || 1),
      pageSize: String(opts?.pageSize || 20),
    });
    if (opts?.division) params.set("division", opts.division);

    const res = await fetch(
      `${this.baseUrl}/api/costdata/search?${params}`,
      {
        headers: { Authorization: `Bearer ${this.apiKey}` },
      }
    );

    if (!res.ok) {
      console.error(`[RSMeans] Search failed: ${res.status}`);
      return { items: [], totalCount: 0, page: 1, pageSize: 20 };
    }

    return res.json();
  }

  /**
   * Get location cost factors for a ZIP code.
   */
  async getLocationFactors(zip: string): Promise<LocationFactor | null> {
    if (!this.isConfigured) return null;

    const res = await fetch(
      `${this.baseUrl}/api/costdata/location-factors/${zip}`,
      {
        headers: { Authorization: `Bearer ${this.apiKey}` },
      }
    );

    if (!res.ok) return null;
    return res.json();
  }

  /**
   * Get a specific cost item by RSMeans line number.
   */
  async getItem(lineNumber: string): Promise<RSMeansItem | null> {
    if (!this.isConfigured) return null;

    const res = await fetch(
      `${this.baseUrl}/api/costdata/${encodeURIComponent(lineNumber)}`,
      {
        headers: { Authorization: `Bearer ${this.apiKey}` },
      }
    );

    if (!res.ok) return null;
    return res.json();
  }
}

export const rsmeans = new RSMeansClient();
