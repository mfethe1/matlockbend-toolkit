/**
 * Procore API Connector
 * OAuth 2.0 Authorization Code flow + REST API client
 */

const PROCORE_BASE = "https://api.procore.com";
const PROCORE_LOGIN = "https://login.procore.com";
const PROCORE_SANDBOX = "https://sandbox.procore.com";

interface ProcoreTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  created_at: number;
}

interface ProcoreProject {
  id: number;
  name: string;
  display_name: string;
  project_number: string | null;
  address: string;
  city: string;
  state_code: string;
  country_code: string;
  zip: string;
  active: boolean;
  company: { id: number; name: string };
}

interface ProcoreBudgetLineItem {
  id: number;
  cost_code: { id: number; name: string; full_code: string };
  line_item_type: { id: number; name: string };
  original_budget_amount: number;
  budget_forecast: number;
  description?: string;
}

export class ProcoreClient {
  private clientId: string;
  private clientSecret: string;
  private redirectUri: string;
  private useSandbox: boolean;

  constructor(opts?: {
    clientId?: string;
    clientSecret?: string;
    redirectUri?: string;
    sandbox?: boolean;
  }) {
    this.clientId = opts?.clientId || process.env.PROCORE_CLIENT_ID || "";
    this.clientSecret = opts?.clientSecret || process.env.PROCORE_CLIENT_SECRET || "";
    this.redirectUri =
      opts?.redirectUri ||
      process.env.PROCORE_REDIRECT_URI ||
      "https://buildbid.app/auth/procore/callback";
    this.useSandbox = opts?.sandbox ?? process.env.NODE_ENV !== "production";
  }

  private get apiBase() {
    return this.useSandbox ? PROCORE_SANDBOX : PROCORE_BASE;
  }

  // ─── OAuth Flow ───────────────────────────────────────────

  /** Generate the authorization URL for the user to visit */
  getAuthorizationUrl(state?: string): string {
    const params = new URLSearchParams({
      client_id: this.clientId,
      response_type: "code",
      redirect_uri: this.redirectUri,
    });
    if (state) params.set("state", state);
    return `${PROCORE_LOGIN}/oauth/authorize?${params}`;
  }

  /** Exchange authorization code for access + refresh tokens */
  async exchangeCode(code: string): Promise<ProcoreTokens> {
    const res = await fetch(`${PROCORE_LOGIN}/oauth/token`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        grant_type: "authorization_code",
        client_id: this.clientId,
        client_secret: this.clientSecret,
        code,
        redirect_uri: this.redirectUri,
      }),
    });

    if (!res.ok) {
      const err = await res.text();
      throw new Error(`Procore token exchange failed: ${res.status} ${err}`);
    }

    return res.json();
  }

  /** Refresh an expired access token */
  async refreshToken(refreshToken: string): Promise<ProcoreTokens> {
    const res = await fetch(`${PROCORE_LOGIN}/oauth/token`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        grant_type: "refresh_token",
        client_id: this.clientId,
        client_secret: this.clientSecret,
        refresh_token: refreshToken,
      }),
    });

    if (!res.ok) {
      throw new Error(`Procore token refresh failed: ${res.status}`);
    }

    return res.json();
  }

  // ─── API Calls ────────────────────────────────────────────

  private async apiGet<T>(
    path: string,
    accessToken: string,
    params?: Record<string, string | number>
  ): Promise<T> {
    const url = new URL(`${this.apiBase}/rest/v1.0${path}`);
    if (params) {
      for (const [k, v] of Object.entries(params)) {
        url.searchParams.set(k, String(v));
      }
    }

    const res = await fetch(url.toString(), {
      headers: { Authorization: `Bearer ${accessToken}` },
    });

    if (!res.ok) {
      const err = await res.text();
      throw new Error(`Procore API error ${path}: ${res.status} ${err}`);
    }

    return res.json();
  }

  /** List all companies the user has access to */
  async listCompanies(accessToken: string) {
    return this.apiGet<Array<{ id: number; name: string }>>(
      "/companies",
      accessToken
    );
  }

  /** List projects in a company */
  async listProjects(
    accessToken: string,
    companyId: number
  ): Promise<ProcoreProject[]> {
    return this.apiGet<ProcoreProject[]>("/projects", accessToken, {
      company_id: companyId,
    });
  }

  /** Get budget views for a project */
  async listBudgetViews(accessToken: string, projectId: number) {
    return this.apiGet<Array<{ id: number; name: string }>>(
      "/budget_views",
      accessToken,
      { project_id: projectId }
    );
  }

  /** Get detailed budget line items from a budget view */
  async getBudgetDetailRows(
    accessToken: string,
    budgetViewId: number,
    projectId: number
  ): Promise<ProcoreBudgetLineItem[]> {
    return this.apiGet<ProcoreBudgetLineItem[]>(
      `/budget_views/${budgetViewId}/detail_rows`,
      accessToken,
      { project_id: projectId }
    );
  }

  /** Push a line item to Procore budget */
  async createBudgetLineItem(
    accessToken: string,
    projectId: number,
    lineItem: {
      cost_code_id: number;
      line_item_type_id: number;
      original_budget_amount: number;
    }
  ) {
    const res = await fetch(
      `${this.apiBase}/rest/v1.0/budget_line_items`,
      {
        method: "POST",
        headers: {
          Authorization: `Bearer ${accessToken}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          project_id: projectId,
          budget_line_item: lineItem,
        }),
      }
    );

    if (!res.ok) {
      const err = await res.text();
      throw new Error(`Procore create budget item failed: ${res.status} ${err}`);
    }

    return res.json();
  }

  /** Convert Procore budget items → BuildBid LineItem format */
  static toBuildBidLineItems(
    procoreItems: ProcoreBudgetLineItem[]
  ): Array<{
    id: string;
    category: string;
    description: string;
    quantity: number;
    unit: string;
    unitCost: number;
    totalCost: number;
    confidence: number;
    source: "manual";
    procoreId: number;
  }> {
    return procoreItems.map((item) => ({
      id: `procore-${item.id}`,
      category: item.cost_code?.name || "Imported",
      description:
        item.description ||
        `${item.cost_code?.full_code || ""} - ${item.cost_code?.name || "Unnamed"}`,
      quantity: 1,
      unit: "LS",
      unitCost: item.original_budget_amount || 0,
      totalCost: item.original_budget_amount || 0,
      confidence: 0.95, // High confidence — came from contractor's own budget
      source: "manual" as const,
      procoreId: item.id,
    }));
  }
}

export const procore = new ProcoreClient();
