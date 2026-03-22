/**
 * Bluebeam Revu Integration Connector
 *
 * Bluebeam Revu is the industry standard for PDF markup and plan review.
 * Their API is RESTful with OAuth 2.0 authentication.
 *
 * Integration points:
 * 1. IMPORT: Parse Bluebeam markup summary CSV/XML → seed BuildBid quantities
 * 2. EXPORT: Generate Bluebeam-compatible markup summary from BuildBid estimate
 * 3. STUDIO: Connect to Bluebeam Studio sessions for collaborative review
 *
 * API Base URLs (by region):
 *   US: https://api.bluebeam.com/publicapi/v1
 *   EU: https://api-eu.bluebeam.com/publicapi/v1
 *   AU: https://api-au.bluebeam.com/publicapi/v1
 *
 * Auth: OAuth 2.0 (Authorization Code flow)
 * Requires: Client ID + Client Secret from Bluebeam Developer Portal
 */

import type { LineItem } from "@/types/estimate";

// ─── Configuration ────────────────────────────────────────────────────────────

const BLUEBEAM_API_BASE = process.env.BLUEBEAM_API_BASE ?? "https://api.bluebeam.com/publicapi/v1";
const BLUEBEAM_AUTH_URL = "https://authserver.bluebeam.com/auth/oauth/authorize";
const BLUEBEAM_TOKEN_URL = "https://authserver.bluebeam.com/auth/token";

export interface BluebeamConfig {
  clientId: string;
  clientSecret: string;
  redirectUri: string;
  region?: "us" | "eu" | "au";
}

export interface BluebeamTokens {
  accessToken: string;
  refreshToken: string;
  expiresAt: number;
}

// ─── OAuth 2.0 ────────────────────────────────────────────────────────────────

export function getBluebeamAuthUrl(config: BluebeamConfig, state: string): string {
  const params = new URLSearchParams({
    response_type: "code",
    client_id: config.clientId,
    redirect_uri: config.redirectUri,
    state,
  });
  return `${BLUEBEAM_AUTH_URL}?${params.toString()}`;
}

export async function exchangeBluebeamCode(
  config: BluebeamConfig,
  code: string
): Promise<BluebeamTokens> {
  const response = await fetch(BLUEBEAM_TOKEN_URL, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({
      grant_type: "authorization_code",
      code,
      client_id: config.clientId,
      client_secret: config.clientSecret,
      redirect_uri: config.redirectUri,
    }),
  });

  if (!response.ok) {
    const err = await response.text();
    throw new Error(`[Bluebeam] Token exchange failed: ${response.status} ${err}`);
  }

  const data = await response.json();
  return {
    accessToken: data.access_token,
    refreshToken: data.refresh_token,
    expiresAt: Date.now() + (data.expires_in ?? 3600) * 1000,
  };
}

export async function refreshBluebeamToken(
  config: BluebeamConfig,
  refreshToken: string
): Promise<BluebeamTokens> {
  const response = await fetch(BLUEBEAM_TOKEN_URL, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({
      grant_type: "refresh_token",
      refresh_token: refreshToken,
      client_id: config.clientId,
      client_secret: config.clientSecret,
    }),
  });

  if (!response.ok) {
    throw new Error(`[Bluebeam] Token refresh failed: ${response.status}`);
  }

  const data = await response.json();
  return {
    accessToken: data.access_token,
    refreshToken: data.refresh_token ?? refreshToken,
    expiresAt: Date.now() + (data.expires_in ?? 3600) * 1000,
  };
}

// ─── Studio Session Management ────────────────────────────────────────────────

export interface BluebeamSession {
  id: string;
  name: string;
  status: string;
  owner: string;
  created: string;
}

async function bluebeamFetch(
  path: string,
  tokens: BluebeamTokens,
  clientId: string,
  options: RequestInit = {}
): Promise<Response> {
  return fetch(`${BLUEBEAM_API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${tokens.accessToken}`,
      client_id: clientId,
      ...((options.headers as Record<string, string>) ?? {}),
    },
  });
}

export async function listBluebeamSessions(
  tokens: BluebeamTokens,
  clientId: string
): Promise<BluebeamSession[]> {
  const response = await bluebeamFetch("/sessions", tokens, clientId);
  if (!response.ok) {
    throw new Error(`[Bluebeam] List sessions failed: ${response.status}`);
  }
  const data = await response.json();
  return data.Sessions ?? data.sessions ?? [];
}

// ─── Markup Summary Import ────────────────────────────────────────────────────

/**
 * Bluebeam markup summary CSV export typically has these columns:
 * Subject, Label, Page Label, Author, Date, Color, Layer, Space, Measurement, ...
 *
 * We extract measurement markups to seed BuildBid quantities.
 */
export interface BluebeamMarkupRow {
  subject: string;
  label: string;
  pageLabel: string;
  author: string;
  measurement: string;
  measurementValue: number;
  measurementUnit: string;
  color: string;
  space?: string;
}

export function parseBluebeamMarkupCSV(csvContent: string): BluebeamMarkupRow[] {
  const lines = csvContent.trim().split("\n");
  if (lines.length < 2) return [];

  const headers = lines[0].split(",").map((h) => h.trim().toLowerCase());
  const subjectIdx = headers.findIndex((h) => h === "subject");
  const labelIdx = headers.findIndex((h) => h === "label");
  const pageIdx = headers.findIndex((h) => h.includes("page"));
  const authorIdx = headers.findIndex((h) => h === "author");
  const measureIdx = headers.findIndex((h) => h === "measurement" || h.includes("measurement") || h.includes("length") || h.includes("area"));
  const colorIdx = headers.findIndex((h) => h === "color");
  const spaceIdx = headers.findIndex((h) => h === "space");

  return lines.slice(1).map((line) => {
    const cols = parseCSVLine(line);
    const measureRaw = measureIdx >= 0 ? cols[measureIdx]?.trim() ?? "" : "";
    const { value, unit } = parseMeasurement(measureRaw);

    return {
      subject: subjectIdx >= 0 ? cols[subjectIdx]?.trim() ?? "" : "",
      label: labelIdx >= 0 ? cols[labelIdx]?.trim() ?? "" : "",
      pageLabel: pageIdx >= 0 ? cols[pageIdx]?.trim() ?? "" : "",
      author: authorIdx >= 0 ? cols[authorIdx]?.trim() ?? "" : "",
      measurement: measureRaw,
      measurementValue: value,
      measurementUnit: unit,
      color: colorIdx >= 0 ? cols[colorIdx]?.trim() ?? "" : "",
      space: spaceIdx >= 0 ? cols[spaceIdx]?.trim() : undefined,
    };
  }).filter((row) => row.measurementValue > 0);
}

function parseMeasurement(raw: string): { value: number; unit: string } {
  if (!raw) return { value: 0, unit: "" };

  // Patterns: "1,234.56 SF", "456.7 LF", "23 EA"
  const match = raw.match(/([\d,.]+)\s*([A-Za-z]+)/);
  if (match) {
    return {
      value: parseFloat(match[1].replace(/,/g, "")),
      unit: match[2].toUpperCase(),
    };
  }

  const numOnly = parseFloat(raw.replace(/,/g, ""));
  return { value: isNaN(numOnly) ? 0 : numOnly, unit: "EA" };
}

/**
 * Convert Bluebeam markup measurements → BuildBid line items.
 * Groups by subject+label to consolidate duplicate measurements.
 */
export function bluebeamMarkupsToLineItems(markups: BluebeamMarkupRow[]): Partial<LineItem>[] {
  // Group by subject + label
  const groups = new Map<string, { total: number; unit: string; pages: Set<string> }>();

  for (const m of markups) {
    const key = `${m.subject}::${m.label}`;
    const existing = groups.get(key);
    if (existing) {
      existing.total += m.measurementValue;
      if (m.pageLabel) existing.pages.add(m.pageLabel);
    } else {
      groups.set(key, {
        total: m.measurementValue,
        unit: m.measurementUnit,
        pages: new Set(m.pageLabel ? [m.pageLabel] : []),
      });
    }
  }

  return Array.from(groups.entries()).map(([key, data], idx) => {
    const [subject, label] = key.split("::");
    const description = label || subject || `Markup ${idx + 1}`;
    const pageNote = data.pages.size > 0 ? ` (${Array.from(data.pages).join(", ")})` : "";

    return {
      id: `bb-import-${idx}`,
      category: detectCategoryFromMarkup(subject, label),
      description: `${description}${pageNote}`,
      quantity: Math.round(data.total * 100) / 100,
      unit: data.unit || "EA",
      unitCost: 0,
      totalCost: 0,
      confidence: 0.92, // Bluebeam measurements are manual = very high confidence
      source: "bluebeam-import" as const,
    };
  });
}

function detectCategoryFromMarkup(subject: string, label: string): string {
  const combined = `${subject} ${label}`.toLowerCase();

  const categoryMap: Record<string, string> = {
    "area": "Finishes",
    "length": "General",
    "count": "General",
    "polyline": "Site Work",
    "cloud": "General",
    "calibration": "General",
    "concrete": "Concrete",
    "steel": "Metals",
    "pipe": "Plumbing",
    "duct": "HVAC",
    "conduit": "Electrical",
    "wall": "Finishes",
    "roof": "Thermal & Moisture",
    "door": "Doors & Windows",
    "window": "Doors & Windows",
  };

  for (const [keyword, category] of Object.entries(categoryMap)) {
    if (combined.includes(keyword)) return category;
  }
  return "General";
}

// ─── EXPORT: BuildBid → Bluebeam Markup Summary ──────────────────────────────

/**
 * Export BuildBid line items as a Bluebeam-compatible markup summary CSV.
 * This can be used as a reference overlay when reviewing in Revu.
 */
export function exportToBluebeamCSV(lineItems: LineItem[], projectName?: string): string {
  const header = "Subject,Label,Page Label,Author,Date,Measurement,Color,Status";
  const rows = lineItems.map((li) => {
    const subject = li.category;
    const label = li.description.replace(/,/g, " ");
    const measurement = `${li.quantity} ${li.unit}`;
    const date = new Date().toISOString().split("T")[0];
    return `"${subject}","${label}","${projectName ?? "BuildBid"}","BuildBid AI","${date}","${measurement}","","Estimated"`;
  });

  return [header, ...rows].join("\n");
}

// ─── Utilities ────────────────────────────────────────────────────────────────

function parseCSVLine(line: string): string[] {
  const result: string[] = [];
  let current = "";
  let inQuotes = false;

  for (const char of line) {
    if (char === '"') {
      inQuotes = !inQuotes;
    } else if (char === "," && !inQuotes) {
      result.push(current);
      current = "";
    } else {
      current += char;
    }
  }
  result.push(current);
  return result;
}
