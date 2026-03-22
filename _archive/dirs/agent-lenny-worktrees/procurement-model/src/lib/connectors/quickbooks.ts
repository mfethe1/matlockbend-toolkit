/**
 * QuickBooks Online (QBO) Integration Connector
 *
 * Connects BuildBid estimates to QuickBooks for invoicing, customer sync,
 * and cost code mapping. Uses Intuit OAuth 2.0 Authorization Code flow.
 *
 * Integration points:
 * 1. EXPORT: Push finalized BuildBid estimates → QBO invoices
 * 2. IMPORT: Pull QBO items/services → seed BuildBid cost database
 * 3. SYNC: Sync customers between BuildBid and QBO
 *
 * API Base URLs:
 *   Production: https://quickbooks.api.intuit.com
 *   Sandbox:    https://sandbox-quickbooks.api.intuit.com
 *
 * Auth: OAuth 2.0 (Authorization Code flow)
 * Requires: Client ID + Client Secret from Intuit Developer Portal
 */

import type { LineItem, Estimate } from "@/types/estimate";

// ─── Configuration ────────────────────────────────────────────────────────────

const QBO_API_PRODUCTION = "https://quickbooks.api.intuit.com";
const QBO_API_SANDBOX = "https://sandbox-quickbooks.api.intuit.com";
const INTUIT_AUTH_URL = "https://appcenter.intuit.com/connect/oauth2";
const INTUIT_TOKEN_URL = "https://oauth.platform.intuit.com/oauth2/v1/tokens/bearer";
const INTUIT_REVOKE_URL = "https://developer.api.intuit.com/v2/oauth2/tokens/revoke";
const INTUIT_USERINFO_URL = "https://accounts.platform.intuit.com/v1/openid_connect/userinfo";

export interface QuickBooksConfig {
  clientId: string;
  clientSecret: string;
  redirectUri: string;
  useSandbox?: boolean;
}

export interface QuickBooksTokens {
  accessToken: string;
  refreshToken: string;
  realmId: string; // Company ID in QBO
  expiresAt: number;
}

// ─── OAuth 2.0 ────────────────────────────────────────────────────────────────

/**
 * Generate the Intuit OAuth 2.0 authorization URL.
 * User clicks this to authorize their QBO account.
 */
export function getQuickBooksAuthUrl(config: QuickBooksConfig, state: string): string {
  const params = new URLSearchParams({
    client_id: config.clientId,
    response_type: "code",
    scope: "com.intuit.quickbooks.accounting",
    redirect_uri: config.redirectUri,
    state,
  });
  return `${INTUIT_AUTH_URL}?${params.toString()}`;
}

/**
 * Exchange the authorization code for access + refresh tokens.
 * Called from the OAuth callback route.
 */
export async function exchangeQuickBooksCode(
  config: QuickBooksConfig,
  code: string,
  realmId: string
): Promise<QuickBooksTokens> {
  const credentials = Buffer.from(`${config.clientId}:${config.clientSecret}`).toString("base64");

  const response = await fetch(INTUIT_TOKEN_URL, {
    method: "POST",
    headers: {
      "Content-Type": "application/x-www-form-urlencoded",
      Authorization: `Basic ${credentials}`,
      Accept: "application/json",
    },
    body: new URLSearchParams({
      grant_type: "authorization_code",
      code,
      redirect_uri: config.redirectUri,
    }),
  });

  if (!response.ok) {
    const err = await response.text();
    throw new Error(`[QuickBooks] Token exchange failed: ${response.status} ${err}`);
  }

  const data = await response.json();
  return {
    accessToken: data.access_token,
    refreshToken: data.refresh_token,
    realmId,
    expiresAt: Date.now() + (data.expires_in ?? 3600) * 1000,
  };
}

/**
 * Refresh an expired access token using the refresh token.
 * QBO access tokens expire in 1 hour; refresh tokens in 100 days.
 */
export async function refreshQuickBooksToken(
  config: QuickBooksConfig,
  tokens: QuickBooksTokens
): Promise<QuickBooksTokens> {
  const credentials = Buffer.from(`${config.clientId}:${config.clientSecret}`).toString("base64");

  const response = await fetch(INTUIT_TOKEN_URL, {
    method: "POST",
    headers: {
      "Content-Type": "application/x-www-form-urlencoded",
      Authorization: `Basic ${credentials}`,
      Accept: "application/json",
    },
    body: new URLSearchParams({
      grant_type: "refresh_token",
      refresh_token: tokens.refreshToken,
    }),
  });

  if (!response.ok) {
    throw new Error(`[QuickBooks] Token refresh failed: ${response.status}`);
  }

  const data = await response.json();
  return {
    accessToken: data.access_token,
    refreshToken: data.refresh_token ?? tokens.refreshToken,
    realmId: tokens.realmId,
    expiresAt: Date.now() + (data.expires_in ?? 3600) * 1000,
  };
}

/**
 * Revoke tokens (disconnect QuickBooks).
 */
export async function revokeQuickBooksToken(
  config: QuickBooksConfig,
  token: string
): Promise<void> {
  const credentials = Buffer.from(`${config.clientId}:${config.clientSecret}`).toString("base64");

  await fetch(INTUIT_REVOKE_URL, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Basic ${credentials}`,
    },
    body: JSON.stringify({ token }),
  });
}

// ─── QBO API Client ───────────────────────────────────────────────────────────

function getApiBase(useSandbox: boolean): string {
  return useSandbox ? QBO_API_SANDBOX : QBO_API_PRODUCTION;
}

async function qboFetch(
  path: string,
  tokens: QuickBooksTokens,
  useSandbox = false,
  options: RequestInit = {}
): Promise<Response> {
  const base = getApiBase(useSandbox);
  const url = `${base}/v3/company/${tokens.realmId}${path}`;

  return fetch(url, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${tokens.accessToken}`,
      Accept: "application/json",
      ...((options.headers as Record<string, string>) ?? {}),
    },
  });
}

// ─── Customer Operations ──────────────────────────────────────────────────────

export interface QBOCustomer {
  Id: string;
  DisplayName: string;
  CompanyName?: string;
  PrimaryEmailAddr?: { Address: string };
  PrimaryPhone?: { FreeFormNumber: string };
  BillAddr?: {
    Line1?: string;
    City?: string;
    CountrySubDivisionCode?: string;
    PostalCode?: string;
  };
  Active: boolean;
}

/**
 * Query customers from QBO.
 */
export async function queryCustomers(
  tokens: QuickBooksTokens,
  useSandbox = false,
  filter?: string
): Promise<QBOCustomer[]> {
  const query = filter
    ? `SELECT * FROM Customer WHERE DisplayName LIKE '%${filter}%' MAXRESULTS 100`
    : "SELECT * FROM Customer MAXRESULTS 100";

  const response = await qboFetch(
    `/query?query=${encodeURIComponent(query)}`,
    tokens,
    useSandbox
  );

  if (!response.ok) {
    const err = await response.text();
    throw new Error(`[QuickBooks] Query customers failed: ${response.status} ${err}`);
  }

  const data = await response.json();
  return data.QueryResponse?.Customer ?? [];
}

/**
 * Create a customer in QBO.
 */
export async function createCustomer(
  tokens: QuickBooksTokens,
  customer: {
    displayName: string;
    companyName?: string;
    email?: string;
    phone?: string;
    address?: { line1: string; city: string; state: string; zip: string };
  },
  useSandbox = false
): Promise<QBOCustomer> {
  const body: Record<string, unknown> = {
    DisplayName: customer.displayName,
  };
  if (customer.companyName) body.CompanyName = customer.companyName;
  if (customer.email) body.PrimaryEmailAddr = { Address: customer.email };
  if (customer.phone) body.PrimaryPhone = { FreeFormNumber: customer.phone };
  if (customer.address) {
    body.BillAddr = {
      Line1: customer.address.line1,
      City: customer.address.city,
      CountrySubDivisionCode: customer.address.state,
      PostalCode: customer.address.zip,
    };
  }

  const response = await qboFetch("/customer", tokens, useSandbox, {
    method: "POST",
    body: JSON.stringify(body),
  });

  if (!response.ok) {
    const err = await response.text();
    throw new Error(`[QuickBooks] Create customer failed: ${response.status} ${err}`);
  }

  const data = await response.json();
  return data.Customer;
}

// ─── Invoice Operations ───────────────────────────────────────────────────────

export interface QBOInvoiceLine {
  Amount: number;
  DetailType: "SalesItemLineDetail";
  Description?: string;
  SalesItemLineDetail: {
    ItemRef?: { value: string; name: string };
    UnitPrice: number;
    Qty: number;
  };
}

export interface QBOInvoice {
  Id?: string;
  DocNumber?: string;
  TxnDate?: string;
  DueDate?: string;
  CustomerRef: { value: string; name?: string };
  Line: QBOInvoiceLine[];
  CustomerMemo?: { value: string };
  PrivateNote?: string;
  TotalAmt?: number;
  Balance?: number;
  EmailStatus?: string;
  SyncToken?: string;
}

/**
 * Convert a BuildBid estimate into QBO invoice line items.
 * Groups by category for cleaner invoicing.
 */
export function estimateToInvoiceLines(estimate: Estimate): QBOInvoiceLine[] {
  return estimate.lineItems.map((li) => ({
    Amount: li.totalCost,
    DetailType: "SalesItemLineDetail" as const,
    Description: `${li.category} — ${li.description}${li.costCode ? ` (${li.costCode})` : ""}`,
    SalesItemLineDetail: {
      UnitPrice: li.unitCost,
      Qty: li.quantity,
    },
  }));
}

/**
 * Create an invoice in QBO from a BuildBid estimate.
 */
export async function createInvoice(
  tokens: QuickBooksTokens,
  estimate: Estimate,
  customerId: string,
  options?: {
    dueDate?: string;
    memo?: string;
    useSandbox?: boolean;
  }
): Promise<QBOInvoice> {
  const lines = estimateToInvoiceLines(estimate);
  const useSandbox = options?.useSandbox ?? false;

  const invoice: QBOInvoice = {
    CustomerRef: { value: customerId },
    Line: lines,
    TxnDate: new Date().toISOString().split("T")[0],
  };

  if (options?.dueDate) invoice.DueDate = options.dueDate;
  if (options?.memo) invoice.CustomerMemo = { value: options.memo };
  invoice.PrivateNote = `BuildBid Estimate: ${estimate.projectName} (${estimate.id})`;

  const response = await qboFetch("/invoice", tokens, useSandbox, {
    method: "POST",
    body: JSON.stringify(invoice),
  });

  if (!response.ok) {
    const err = await response.text();
    throw new Error(`[QuickBooks] Create invoice failed: ${response.status} ${err}`);
  }

  const data = await response.json();
  return data.Invoice;
}

/**
 * Query invoices from QBO.
 */
export async function queryInvoices(
  tokens: QuickBooksTokens,
  useSandbox = false,
  maxResults = 100
): Promise<QBOInvoice[]> {
  const query = `SELECT * FROM Invoice ORDERBY TxnDate DESC MAXRESULTS ${maxResults}`;

  const response = await qboFetch(
    `/query?query=${encodeURIComponent(query)}`,
    tokens,
    useSandbox
  );

  if (!response.ok) {
    const err = await response.text();
    throw new Error(`[QuickBooks] Query invoices failed: ${response.status} ${err}`);
  }

  const data = await response.json();
  return data.QueryResponse?.Invoice ?? [];
}

/**
 * Send an invoice via email through QBO.
 */
export async function sendInvoice(
  tokens: QuickBooksTokens,
  invoiceId: string,
  email?: string,
  useSandbox = false
): Promise<void> {
  const emailParam = email ? `?sendTo=${encodeURIComponent(email)}` : "";
  const response = await qboFetch(
    `/invoice/${invoiceId}/send${emailParam}`,
    tokens,
    useSandbox,
    { method: "POST" }
  );

  if (!response.ok) {
    const err = await response.text();
    throw new Error(`[QuickBooks] Send invoice failed: ${response.status} ${err}`);
  }
}

// ─── Items / Services (Cost Import) ──────────────────────────────────────────

export interface QBOItem {
  Id: string;
  Name: string;
  Description?: string;
  Type: "Service" | "Inventory" | "NonInventory" | "Group" | "Category";
  UnitPrice?: number;
  PurchaseCost?: number;
  Active: boolean;
  FullyQualifiedName?: string;
}

/**
 * Query items/services from QBO.
 * These can be imported as BuildBid cost database entries.
 */
export async function queryItems(
  tokens: QuickBooksTokens,
  useSandbox = false,
  filter?: string
): Promise<QBOItem[]> {
  const query = filter
    ? `SELECT * FROM Item WHERE Name LIKE '%${filter}%' MAXRESULTS 1000`
    : "SELECT * FROM Item MAXRESULTS 1000";

  const response = await qboFetch(
    `/query?query=${encodeURIComponent(query)}`,
    tokens,
    useSandbox
  );

  if (!response.ok) {
    const err = await response.text();
    throw new Error(`[QuickBooks] Query items failed: ${response.status} ${err}`);
  }

  const data = await response.json();
  return data.QueryResponse?.Item ?? [];
}

/**
 * Convert QBO items → BuildBid line items for cost database seeding.
 */
export function qboItemsToLineItems(items: QBOItem[]): Partial<LineItem>[] {
  return items
    .filter((item) => item.Active && (item.Type === "Service" || item.Type === "NonInventory" || item.Type === "Inventory"))
    .map((item, idx) => ({
      id: `qbo-import-${item.Id}`,
      category: detectCategoryFromQBOItem(item),
      description: item.Description || item.Name,
      quantity: 1,
      unit: "EA",
      unitCost: item.UnitPrice ?? item.PurchaseCost ?? 0,
      totalCost: item.UnitPrice ?? item.PurchaseCost ?? 0,
      confidence: 0.95, // QBO items are user-entered = high confidence
      source: "quickbooks-import" as const,
      notes: `QBO Item: ${item.FullyQualifiedName ?? item.Name} (ID: ${item.Id})`,
    }));
}

/**
 * Map QBO item names to CSI divisions for auto-categorization.
 */
function detectCategoryFromQBOItem(item: QBOItem): string {
  const name = `${item.Name} ${item.Description ?? ""}`.toLowerCase();

  // Order matters: more specific keywords first to avoid substring collisions
  // (e.g. "plumber" contains "lumber", so check "plumb" before "lumber")
  const categoryRules: [string, string][] = [
    ["plumbing", "Plumbing"],
    ["plumber", "Plumbing"],
    ["pipe", "Plumbing"],
    ["concrete", "Concrete"],
    ["masonry", "Masonry"],
    ["steel", "Metals"],
    ["metal", "Metals"],
    ["wood", "Wood, Plastics & Composites"],
    ["framing", "Wood, Plastics & Composites"],
    ["lumber", "Wood, Plastics & Composites"],
    ["insulation", "Thermal & Moisture"],
    ["roofing", "Thermal & Moisture"],
    ["waterproof", "Thermal & Moisture"],
    ["door", "Openings"],
    ["window", "Openings"],
    ["glazing", "Openings"],
    ["drywall", "Finishes"],
    ["paint", "Finishes"],
    ["tile", "Finishes"],
    ["flooring", "Finishes"],
    ["carpet", "Finishes"],
    ["hvac", "HVAC"],
    ["duct", "HVAC"],
    ["mechanical", "HVAC"],
    ["electric", "Electrical"],
    ["wiring", "Electrical"],
    ["conduit", "Electrical"],
    ["panel", "Electrical"],
    ["excavat", "Earthwork"],
    ["grading", "Earthwork"],
    ["demolition", "Demolition"],
    ["demo", "Demolition"],
    ["site", "Site Work"],
    ["landscap", "Site Work"],
    ["fire", "Fire Protection"],
    ["sprinkler", "Fire Protection"],
    ["elevator", "Conveying Equipment"],
  ];

  for (const [keyword, category] of categoryRules) {
    if (name.includes(keyword)) return category;
  }
  return "General";
}

// ─── Company Info ─────────────────────────────────────────────────────────────

export interface QBOCompanyInfo {
  CompanyName: string;
  LegalName?: string;
  CompanyAddr?: {
    Line1?: string;
    City?: string;
    CountrySubDivisionCode?: string;
    PostalCode?: string;
  };
  FiscalYearStartMonth?: string;
  Country?: string;
}

/**
 * Get company info (useful to verify the connection is working).
 */
export async function getCompanyInfo(
  tokens: QuickBooksTokens,
  useSandbox = false
): Promise<QBOCompanyInfo> {
  const response = await qboFetch(
    `/companyinfo/${tokens.realmId}`,
    tokens,
    useSandbox
  );

  if (!response.ok) {
    const err = await response.text();
    throw new Error(`[QuickBooks] Get company info failed: ${response.status} ${err}`);
  }

  const data = await response.json();
  return data.CompanyInfo;
}

// ─── Health Check ─────────────────────────────────────────────────────────────

/**
 * Quick health check — tries to read company info to verify tokens are valid.
 */
export async function healthCheck(
  tokens: QuickBooksTokens,
  useSandbox = false
): Promise<{ ok: boolean; company?: string; error?: string }> {
  try {
    const info = await getCompanyInfo(tokens, useSandbox);
    return { ok: true, company: info.CompanyName };
  } catch (err) {
    return { ok: false, error: err instanceof Error ? err.message : String(err) };
  }
}
