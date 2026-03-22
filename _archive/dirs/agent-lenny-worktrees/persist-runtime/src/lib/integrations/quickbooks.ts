import { IntegrationConnectorBase, TokenPayload } from "@/lib/integrations/connector-base";
import crypto from "node:crypto";

/* ------------------------------------------------------------------ */
/*  Types                                                              */
/* ------------------------------------------------------------------ */

type QboQueryResponse<T = Record<string, unknown>> = {
  QueryResponse: Record<string, T[]> & { startPosition?: number; maxResults?: number; totalCount?: number };
};

type QboCompanyResponse = { CompanyInfo: Record<string, unknown> };

/* ------------------------------------------------------------------ */
/*  QuickBooks Online Connector                                        */
/* ------------------------------------------------------------------ */

export class QuickBooksConnector extends IntegrationConnectorBase {
  /**
   * Use the sandbox API when QUICKBOOKS_SANDBOX=true (dev/staging).
   * Intuit sandbox: https://sandbox-quickbooks.api.intuit.com
   * Production:     https://quickbooks.api.intuit.com
   */
  private get apiBase() {
    return process.env.QUICKBOOKS_SANDBOX === "true"
      ? "https://sandbox-quickbooks.api.intuit.com"
      : "https://quickbooks.api.intuit.com";
  }

  constructor() {
    super({
      provider: "quickbooks",
      authBaseUrl: "https://appcenter.intuit.com/connect/oauth2",
      tokenUrl: "https://oauth.platform.intuit.com/oauth2/v1/tokens/bearer",
      defaultScopes: ["com.intuit.quickbooks.accounting"],
      rateLimit: { retries: 4, initialDelayMs: 500, retryableStatusCodes: [408, 429, 500, 502, 503, 504] },
    });
  }

  /* ---------------------------------------------------------------- */
  /*  OAuth                                                            */
  /* ---------------------------------------------------------------- */

  override getAuthorizationUrl(params: {
    redirectUri: string;
    state: string;
    scopes?: string[];
    extras?: Record<string, string>;
  }): string {
    const clientId = this.env("QUICKBOOKS_CLIENT_ID");
    return super.getAuthorizationUrl({
      ...params,
      extras: { client_id: clientId, ...(params.extras ?? {}) },
    });
  }

  override async exchangeCodeForToken(code: string, redirectUri: string): Promise<TokenPayload> {
    const { clientId, clientSecret } = this.credentials();

    const body = new URLSearchParams({
      grant_type: "authorization_code",
      code,
      redirect_uri: redirectUri,
    });

    const token = await this.requestJson<any>(this.tokenUrl!, {
      method: "POST",
      headers: {
        Authorization: `Basic ${Buffer.from(`${clientId}:${clientSecret}`).toString("base64")}`,
        Accept: "application/json",
        "Content-Type": "application/x-www-form-urlencoded",
      },
      body,
    });

    return {
      accessToken: token.access_token,
      refreshToken: token.refresh_token,
      expiresAt: new Date(Date.now() + token.expires_in * 1000).toISOString(),
      scopes: token.scope?.split(" ") ?? this.defaultScopes,
      // realmId may come from callback query param — merged by callback route
      metadata: { realmId: token.realmId ?? null },
    };
  }

  override async refreshAccessToken(refreshToken: string): Promise<TokenPayload> {
    const { clientId, clientSecret } = this.credentials();

    const body = new URLSearchParams({ grant_type: "refresh_token", refresh_token: refreshToken });
    const token = await this.requestJson<any>(this.tokenUrl!, {
      method: "POST",
      headers: {
        Authorization: `Basic ${Buffer.from(`${clientId}:${clientSecret}`).toString("base64")}`,
        Accept: "application/json",
        "Content-Type": "application/x-www-form-urlencoded",
      },
      body,
    });

    return {
      accessToken: token.access_token,
      refreshToken: token.refresh_token,
      expiresAt: new Date(Date.now() + token.expires_in * 1000).toISOString(),
      scopes: token.scope?.split(" ") ?? this.defaultScopes,
      metadata: {},
    };
  }

  /* ---------------------------------------------------------------- */
  /*  Token management with auto-refresh                               */
  /* ---------------------------------------------------------------- */

  /**
   * Returns a valid access token, transparently refreshing if expired
   * or about to expire (5-minute buffer).
   */
  private async getValidToken(userId: string) {
    const stored = await this.getToken(userId);
    if (!stored?.accessToken) throw new Error("QuickBooks not connected — no token found");

    const realmId = stored.metadata?.realmId as string | undefined;
    if (!realmId) throw new Error("Missing QuickBooks realmId — please reconnect");

    const expiresAt = stored.expiresAt ? new Date(stored.expiresAt).getTime() : 0;
    const needsRefresh = expiresAt < Date.now() + 5 * 60_000;

    if (needsRefresh && stored.refreshToken) {
      const refreshed = await this.refreshAccessToken(stored.refreshToken);
      // Preserve realmId from original token
      refreshed.metadata = { ...refreshed.metadata, realmId };
      await this.saveToken(userId, refreshed);
      return { accessToken: refreshed.accessToken, realmId };
    }

    return { accessToken: stored.accessToken, realmId };
  }

  /* ---------------------------------------------------------------- */
  /*  QBO API helpers                                                  */
  /* ---------------------------------------------------------------- */

  private qboHeaders(accessToken: string) {
    return {
      Authorization: `Bearer ${accessToken}`,
      Accept: "application/json",
    };
  }

  /**
   * Paginated QBO query — fetches all pages automatically.
   * QBO max page size is 1000.
   */
  private async queryAll<T = Record<string, unknown>>(
    realmId: string,
    accessToken: string,
    entity: string,
    where?: string,
    pageSize = 1000
  ): Promise<T[]> {
    const results: T[] = [];
    let startPosition = 1;
    const base = `${this.apiBase}/v3/company/${realmId}/query`;

    while (true) {
      const whereClause = where ? ` WHERE ${where}` : "";
      const q = `SELECT * FROM ${entity}${whereClause} STARTPOSITION ${startPosition} MAXRESULTS ${pageSize}`;
      const url = `${base}?query=${encodeURIComponent(q)}`;

      const resp = await this.withRetry(() =>
        fetch(url, { headers: this.qboHeaders(accessToken) })
      );

      if (resp.status === 401) throw new Error("QBO_TOKEN_EXPIRED");

      if (!resp.ok) {
        const text = await resp.text();
        throw new Error(`QBO query failed (${resp.status}): ${text}`);
      }

      const json = (await resp.json()) as QboQueryResponse<T>;
      const page = json.QueryResponse[entity] ?? [];
      results.push(...page);

      if (page.length < pageSize) break;
      startPosition += pageSize;
    }

    return results;
  }

  /**
   * Fetch a single entity by URL with auto-retry.
   */
  private async fetchEntity<T>(url: string, accessToken: string): Promise<T> {
    const resp = await this.withRetry(() =>
      fetch(url, { headers: this.qboHeaders(accessToken) })
    );
    if (resp.status === 401) throw new Error("QBO_TOKEN_EXPIRED");
    if (!resp.ok) {
      const text = await resp.text();
      throw new Error(`QBO fetch failed (${resp.status}): ${text}`);
    }
    return (await resp.json()) as T;
  }

  /* ---------------------------------------------------------------- */
  /*  Sync — full accounting data pull                                 */
  /* ---------------------------------------------------------------- */

  override async performSync(userId: string): Promise<Record<string, unknown>> {
    const { accessToken, realmId } = await this.getValidToken(userId);
    const companyUrl = `${this.apiBase}/v3/company/${realmId}/companyinfo/${realmId}`;

    // Parallel fetch of all entity types — paginated
    const [company, accounts, vendors, bills, invoices, items, estimates, customers, timeActivities, purchases] =
      await Promise.all([
        this.fetchEntity<QboCompanyResponse>(companyUrl, accessToken),
        this.queryAll(realmId, accessToken, "Account"),
        this.queryAll(realmId, accessToken, "Vendor"),
        this.queryAll(realmId, accessToken, "Bill"),
        this.queryAll(realmId, accessToken, "Invoice"),
        this.queryAll(realmId, accessToken, "Item"),
        this.queryAll(realmId, accessToken, "Estimate"),
        this.queryAll(realmId, accessToken, "Customer"),
        this.queryAll(realmId, accessToken, "TimeActivity"),
        this.queryAll(realmId, accessToken, "Purchase"),
      ]);

    // Map invoices to estimates (linked transactions)
    const estimateToInvoiceMappings = invoices.map((invoice: any) => ({
      invoiceId: invoice.Id,
      customerRef: invoice.CustomerRef?.value,
      totalAmt: invoice.TotalAmt,
      linkedTxn: invoice.LinkedTxn ?? [],
    }));

    // Job costing from bills + purchases
    const jobCosting = [
      ...bills.map((bill: any) => ({
        type: "bill" as const,
        id: bill.Id,
        totalAmt: bill.TotalAmt,
        vendorRef: bill.VendorRef?.value,
        lines: (bill.Line ?? []).map((line: any) => ({
          amount: line.Amount,
          description: line.Description,
          accountRef: line.AccountBasedExpenseLineDetail?.AccountRef?.value,
          classRef: line.AccountBasedExpenseLineDetail?.ClassRef?.value,
          customerRef: line.AccountBasedExpenseLineDetail?.CustomerRef?.value,
        })),
      })),
      ...purchases.map((purchase: any) => ({
        type: "purchase" as const,
        id: purchase.Id,
        totalAmt: purchase.TotalAmt,
        entityRef: purchase.EntityRef?.value,
        lines: (purchase.Line ?? []).map((line: any) => ({
          amount: line.Amount,
          description: line.Description,
          accountRef: line.AccountBasedExpenseLineDetail?.AccountRef?.value,
          classRef: line.AccountBasedExpenseLineDetail?.ClassRef?.value,
          customerRef: line.AccountBasedExpenseLineDetail?.CustomerRef?.value,
        })),
      })),
    ];

    // Labor from time activities
    const labor = timeActivities.map((ta: any) => ({
      id: ta.Id,
      employeeRef: ta.EmployeeRef?.value,
      vendorRef: ta.VendorRef?.value,
      customerRef: ta.CustomerRef?.value,
      hours: ta.Hours,
      minutes: ta.Minutes,
      hourlyRate: ta.HourlyRate?.value,
      billableStatus: ta.BillableStatus,
      description: ta.Description,
      txnDate: ta.TxnDate,
    }));

    const result = {
      syncedAt: new Date().toISOString(),
      realmId,
      companyInfo: company?.CompanyInfo ?? {},
      chartOfAccounts: accounts,
      vendors,
      customers,
      bills,
      invoices,
      estimates,
      items,
      purchases,
      timeActivities: labor,
      estimateToInvoiceMappings,
      jobCosting,
      counts: {
        accounts: accounts.length,
        vendors: vendors.length,
        customers: customers.length,
        bills: bills.length,
        invoices: invoices.length,
        estimates: estimates.length,
        items: items.length,
        purchases: purchases.length,
        timeActivities: timeActivities.length,
      },
    };

    await this.logSyncEvent(userId, "success", {
      records: estimateToInvoiceMappings.length + jobCosting.length + labor.length,
      counts: result.counts,
    });

    return result;
  }

  /* ---------------------------------------------------------------- */
  /*  Webhook                                                          */
  /* ---------------------------------------------------------------- */

  override async registerWebhook(callbackUrl: string, userId: string): Promise<Record<string, unknown>> {
    const token = await this.getToken(userId);
    if (!token) throw new Error("QuickBooks not connected");

    return {
      registered: true,
      provider: this.provider,
      callbackUrl,
      note: "QBO webhooks are configured in the Intuit developer dashboard; this records the callback URL for app metadata.",
    };
  }

  override async handleWebhook(payload: unknown, headers: Headers): Promise<Record<string, unknown>> {
    // Verify webhook signature (Intuit signs with HMAC-SHA256)
    const webhookVerifierToken = process.env.QUICKBOOKS_WEBHOOK_VERIFIER_TOKEN;
    const signature = headers.get("intuit-signature");

    if (webhookVerifierToken && signature) {
      const expected = crypto
        .createHmac("sha256", webhookVerifierToken)
        .update(JSON.stringify(payload))
        .digest("base64");

      if (signature !== expected) {
        throw new Error("Invalid webhook signature");
      }
    }

    return { received: true, provider: this.provider, payload };
  }

  /* ---------------------------------------------------------------- */
  /*  Internals                                                        */
  /* ---------------------------------------------------------------- */

  private credentials() {
    return {
      clientId: this.env("QUICKBOOKS_CLIENT_ID"),
      clientSecret: this.env("QUICKBOOKS_CLIENT_SECRET"),
    };
  }
}
