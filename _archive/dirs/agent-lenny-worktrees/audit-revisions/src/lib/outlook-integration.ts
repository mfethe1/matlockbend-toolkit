/**
 * Outlook / Microsoft Graph Email Integration
 *
 * Communications Agent for BuildBid — reads project inbox,
 * drafts bid invitations, parses sub responses, tracks outreach.
 *
 * Uses Microsoft Graph API via MSAL (OAuth2 PKCE flow).
 */

import { ConfidentialClientApplication, type Configuration } from "@azure/msal-node";

// ─── Types ──────────────────────────────────────────────────────────

export interface OutlookConfig {
  clientId: string;
  clientSecret: string;
  tenantId: string;
  redirectUri: string;
}

export interface EmailMessage {
  id: string;
  subject: string;
  from: string;
  fromEmail: string;
  to: string[];
  cc: string[];
  body: string;
  bodyPreview: string;
  receivedAt: string;
  hasAttachments: boolean;
  isRead: boolean;
  conversationId: string;
  importance: "low" | "normal" | "high";
}

export interface EmailDraft {
  to: string[];
  cc?: string[];
  bcc?: string[];
  subject: string;
  body: string;
  bodyType?: "html" | "text";
  attachments?: EmailAttachment[];
  importance?: "low" | "normal" | "high";
  replyTo?: string; // messageId to reply to
}

export interface EmailAttachment {
  name: string;
  contentType: string;
  contentBytes: string; // base64
}

export interface EmailSearchResult {
  messages: EmailMessage[];
  totalCount: number;
  nextPageToken?: string;
}

export interface BidInvitation {
  subcontractorName: string;
  subcontractorEmail: string;
  projectName: string;
  tradePackage: string;
  divisionCode: string;
  scopeSummary: string;
  bidDeadline: string;
  estimatedValue?: number;
  attachments?: EmailAttachment[];
}

export interface OutreachTracking {
  id: string;
  subEmail: string;
  subName: string;
  projectName: string;
  tradePackage: string;
  sentAt: string;
  status: "draft" | "sent" | "opened" | "clicked" | "responded" | "bid_received";
  followUpCount: number;
  lastFollowUpAt?: string;
  responseData?: {
    bidAmount?: number;
    notes?: string;
    receivedAt?: string;
  };
}

// ─── MSAL Client ────────────────────────────────────────────────────

let msalClient: ConfidentialClientApplication | null = null;
let cachedToken: { token: string; expiresAt: number } | null = null;

function getMsalClient(config: OutlookConfig): ConfidentialClientApplication {
  if (msalClient) return msalClient;

  const msalConfig: Configuration = {
    auth: {
      clientId: config.clientId,
      clientSecret: config.clientSecret,
      authority: `https://login.microsoftonline.com/${config.tenantId}`,
    },
  };

  msalClient = new ConfidentialClientApplication(msalConfig);
  return msalClient;
}

async function getAccessToken(config: OutlookConfig): Promise<string> {
  // Check cache
  if (cachedToken && cachedToken.expiresAt > Date.now() + 60000) {
    return cachedToken.token;
  }

  const client = getMsalClient(config);
  const result = await client.acquireTokenByClientCredential({
    scopes: ["https://graph.microsoft.com/.default"],
  });

  if (!result?.accessToken) {
    throw new Error("Failed to acquire access token from Microsoft Graph");
  }

  cachedToken = {
    token: result.accessToken,
    expiresAt: Date.now() + (result.expiresOn ? result.expiresOn.getTime() - Date.now() : 3600000),
  };

  return result.accessToken;
}

// ─── Graph API Calls ────────────────────────────────────────────────

async function graphFetch(
  config: OutlookConfig,
  endpoint: string,
  options?: RequestInit,
): Promise<Response> {
  const token = await getAccessToken(config);
  const url = `https://graph.microsoft.com/v1.0${endpoint}`;
  
  return fetch(url, {
    ...options,
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });
}

// ─── Email Operations ───────────────────────────────────────────────

/**
 * Read inbox messages with optional filtering.
 */
export async function readInbox(
  config: OutlookConfig,
  userId: string,
  options?: {
    top?: number;
    skip?: number;
    filter?: string;
    search?: string;
    orderBy?: string;
    select?: string[];
  },
): Promise<EmailSearchResult> {
  const params = new URLSearchParams();
  if (options?.top) params.set("$top", String(options.top));
  if (options?.skip) params.set("$skip", String(options.skip));
  if (options?.filter) params.set("$filter", options.filter);
  if (options?.search) params.set("$search", `"${options.search}"`);
  if (options?.orderBy) params.set("$orderby", options.orderBy);
  if (options?.select) params.set("$select", options.select.join(","));

  const endpoint = `/users/${userId}/messages?${params.toString()}`;
  const res = await graphFetch(config, endpoint);

  if (!res.ok) {
    const err = await res.text();
    throw new Error(`Graph API error (${res.status}): ${err}`);
  }

  const data = await res.json();
  const messages: EmailMessage[] = (data.value || []).map(mapGraphMessage);

  return {
    messages,
    totalCount: data["@odata.count"] ?? messages.length,
    nextPageToken: data["@odata.nextLink"],
  };
}

/**
 * Search for emails matching a query.
 */
export async function searchEmails(
  config: OutlookConfig,
  userId: string,
  query: string,
  top: number = 25,
): Promise<EmailMessage[]> {
  const result = await readInbox(config, userId, {
    search: query,
    top,
    orderBy: "receivedDateTime desc",
  });
  return result.messages;
}

/**
 * Send an email.
 */
export async function sendEmail(
  config: OutlookConfig,
  userId: string,
  draft: EmailDraft,
): Promise<void> {
  const message: Record<string, unknown> = {
    subject: draft.subject,
    body: {
      contentType: draft.bodyType === "text" ? "Text" : "HTML",
      content: draft.body,
    },
    toRecipients: draft.to.map((email) => ({
      emailAddress: { address: email },
    })),
    importance: draft.importance || "normal",
  };

  if (draft.cc?.length) {
    message.ccRecipients = draft.cc.map((email) => ({
      emailAddress: { address: email },
    }));
  }

  if (draft.bcc?.length) {
    message.bccRecipients = draft.bcc.map((email) => ({
      emailAddress: { address: email },
    }));
  }

  if (draft.attachments?.length) {
    message.attachments = draft.attachments.map((att) => ({
      "@odata.type": "#microsoft.graph.fileAttachment",
      name: att.name,
      contentType: att.contentType,
      contentBytes: att.contentBytes,
    }));
  }

  const endpoint = `/users/${userId}/sendMail`;
  const res = await graphFetch(config, endpoint, {
    method: "POST",
    body: JSON.stringify({ message, saveToSentItems: true }),
  });

  if (!res.ok) {
    const err = await res.text();
    throw new Error(`Failed to send email (${res.status}): ${err}`);
  }
}

/**
 * Reply to an existing email.
 */
export async function replyToEmail(
  config: OutlookConfig,
  userId: string,
  messageId: string,
  body: string,
  bodyType: "html" | "text" = "html",
): Promise<void> {
  const endpoint = `/users/${userId}/messages/${messageId}/reply`;
  const res = await graphFetch(config, endpoint, {
    method: "POST",
    body: JSON.stringify({
      message: {
        body: {
          contentType: bodyType === "text" ? "Text" : "HTML",
          content: body,
        },
      },
    }),
  });

  if (!res.ok) {
    const err = await res.text();
    throw new Error(`Failed to reply (${res.status}): ${err}`);
  }
}

/**
 * Create a draft email (saved but not sent).
 */
export async function createDraft(
  config: OutlookConfig,
  userId: string,
  draft: EmailDraft,
): Promise<string> {
  const message: Record<string, unknown> = {
    subject: draft.subject,
    body: {
      contentType: draft.bodyType === "text" ? "Text" : "HTML",
      content: draft.body,
    },
    toRecipients: draft.to.map((email) => ({
      emailAddress: { address: email },
    })),
    importance: draft.importance || "normal",
  };

  if (draft.cc?.length) {
    message.ccRecipients = draft.cc.map((email) => ({
      emailAddress: { address: email },
    }));
  }

  const endpoint = `/users/${userId}/messages`;
  const res = await graphFetch(config, endpoint, {
    method: "POST",
    body: JSON.stringify(message),
  });

  if (!res.ok) {
    const err = await res.text();
    throw new Error(`Failed to create draft (${res.status}): ${err}`);
  }

  const data = await res.json();
  return data.id;
}

// ─── Bid Invitation Templates ───────────────────────────────────────

/**
 * Generate a professional bid invitation email for a subcontractor.
 */
export function generateBidInvitationEmail(invitation: BidInvitation): EmailDraft {
  const valueStr = invitation.estimatedValue
    ? `<p><strong>Estimated Scope Value:</strong> $${invitation.estimatedValue.toLocaleString()}</p>`
    : "";

  const html = `
<!DOCTYPE html>
<html>
<head><style>
  body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; color: #1a1a2e; line-height: 1.6; }
  .header { background: linear-gradient(135deg, #1e3a5f, #0f172a); color: white; padding: 24px 32px; border-radius: 12px 12px 0 0; }
  .header h1 { margin: 0; font-size: 22px; }
  .header p { margin: 4px 0 0; opacity: 0.8; font-size: 14px; }
  .content { padding: 24px 32px; background: #ffffff; border: 1px solid #e2e8f0; }
  .scope-box { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 16px; margin: 16px 0; }
  .scope-box h3 { margin: 0 0 8px; color: #1e3a5f; font-size: 16px; }
  .cta { display: inline-block; background: #2563eb; color: white; padding: 12px 32px; border-radius: 8px; text-decoration: none; font-weight: bold; margin: 16px 0; }
  .footer { padding: 16px 32px; background: #f1f5f9; border-radius: 0 0 12px 12px; font-size: 12px; color: #64748b; }
  .deadline { color: #dc2626; font-weight: bold; }
</style></head>
<body>
  <div class="header">
    <h1>📋 Invitation to Bid</h1>
    <p>${invitation.projectName}</p>
  </div>
  <div class="content">
    <p>Dear ${invitation.subcontractorName},</p>
    <p>We are pleased to invite your firm to submit a bid for the following scope of work:</p>
    
    <div class="scope-box">
      <h3>📦 Division ${invitation.divisionCode} — ${invitation.tradePackage}</h3>
      <p>${invitation.scopeSummary}</p>
      ${valueStr}
    </div>
    
    <p><strong>Bid Deadline:</strong> <span class="deadline">${invitation.bidDeadline}</span></p>
    
    <p>Please review the attached scope documents and submit your bid by the deadline above. If you have any questions or require clarification, please reply to this email.</p>
    
    <a href="#" class="cta">View Full Scope Package →</a>
    
    <p>We look forward to working with you on this project.</p>
    
    <p>Best regards,<br/>
    <strong>BuildBid Estimating Team</strong></p>
  </div>
  <div class="footer">
    <p>This bid invitation was generated by BuildBid.app — AI-powered construction estimating.</p>
    <p>If you no longer wish to receive bid invitations, please reply with "UNSUBSCRIBE".</p>
  </div>
</body>
</html>`;

  return {
    to: [invitation.subcontractorEmail],
    subject: `[Bid Invitation] ${invitation.projectName} — Div ${invitation.divisionCode} ${invitation.tradePackage}`,
    body: html,
    bodyType: "html",
    importance: "high",
    attachments: invitation.attachments,
  };
}

/**
 * Generate a follow-up reminder email.
 */
export function generateFollowUpEmail(
  invitation: BidInvitation,
  followUpNumber: number,
  daysRemaining: number,
): EmailDraft {
  const urgency = daysRemaining <= 2 ? "⚠️ FINAL REMINDER" : `Reminder #${followUpNumber}`;

  const html = `
<!DOCTYPE html>
<html>
<head><style>
  body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; color: #1a1a2e; line-height: 1.6; }
  .content { padding: 24px 32px; }
  .deadline { color: #dc2626; font-weight: bold; font-size: 18px; }
</style></head>
<body>
  <div class="content">
    <p>Dear ${invitation.subcontractorName},</p>
    <p>This is a friendly reminder regarding your pending bid for:</p>
    <p><strong>${invitation.projectName} — Division ${invitation.divisionCode} (${invitation.tradePackage})</strong></p>
    <p>Bid deadline: <span class="deadline">${invitation.bidDeadline} (${daysRemaining} day${daysRemaining !== 1 ? "s" : ""} remaining)</span></p>
    <p>Please submit your bid at your earliest convenience. If you need a deadline extension or have decided not to bid, please let us know.</p>
    <p>Best regards,<br/><strong>BuildBid Estimating Team</strong></p>
  </div>
</body>
</html>`;

  return {
    to: [invitation.subcontractorEmail],
    subject: `${urgency}: ${invitation.projectName} — Div ${invitation.divisionCode} ${invitation.tradePackage}`,
    body: html,
    bodyType: "html",
    importance: daysRemaining <= 2 ? "high" : "normal",
  };
}

// ─── Email Parsing ──────────────────────────────────────────────────

/**
 * Attempt to extract bid pricing from a sub's reply email.
 * Returns extracted amounts or null if not parseable.
 */
export function parseBidResponse(emailBody: string): {
  amounts: number[];
  hasAttachment: boolean;
  isDecline: boolean;
  isExtensionRequest: boolean;
  rawExcerpt: string;
} {
  const lower = emailBody.toLowerCase();

  // Check for decline
  const isDecline =
    /\b(not\s+bidding|no\s+bid|decline|pass\s+on|not\s+interested|unable\s+to\s+bid)\b/i.test(lower);

  // Check for extension request
  const isExtensionRequest =
    /\b(extension|more\s+time|additional\s+time|additional\s+days|push\s+back|extend\s+deadline|few\s+more\s+days)\b/i.test(lower);

  // Extract dollar amounts
  const amountPattern = /\$[\d,]+(?:\.\d{2})?/g;
  const matches = emailBody.match(amountPattern) || [];
  const amounts = matches
    .map((m) => parseFloat(m.replace(/[$,]/g, "")))
    .filter((n) => !isNaN(n) && n > 100); // Filter trivial amounts

  // Check for attachment indicators
  const hasAttachment = /\b(attached|attachment|see\s+enclosed|enclosed\s+bid|bid\s+form)\b/i.test(lower);

  // Get first 500 chars as excerpt
  const rawExcerpt = emailBody.replace(/<[^>]+>/g, "").substring(0, 500);

  return {
    amounts,
    hasAttachment,
    isDecline,
    isExtensionRequest,
    rawExcerpt,
  };
}

// ─── Subcontractor Database ─────────────────────────────────────────

export interface Subcontractor {
  id: string;
  name: string;
  companyName: string;
  email: string;
  phone?: string;
  trades: string[]; // CSI division codes
  region: string; // State or metro area
  rating?: number; // 1-5
  pastBidCount?: number;
  winRate?: number; // 0-1
  notes?: string;
  status: "active" | "inactive" | "do_not_contact";
  createdAt: string;
  lastContactedAt?: string;
}

/**
 * Match subcontractors to a trade package by CSI division + region.
 */
export function matchSubsToPackage(
  subs: Subcontractor[],
  divisionCode: string,
  region?: string,
): Subcontractor[] {
  return subs
    .filter((sub) => {
      if (sub.status !== "active") return false;
      if (!sub.trades.includes(divisionCode)) return false;
      if (region && sub.region !== region) return false;
      return true;
    })
    .sort((a, b) => {
      // Sort by rating desc, then win rate desc
      const ratingDiff = (b.rating || 3) - (a.rating || 3);
      if (ratingDiff !== 0) return ratingDiff;
      return (b.winRate || 0) - (a.winRate || 0);
    });
}

// ─── Helpers ────────────────────────────────────────────────────────

function mapGraphMessage(msg: Record<string, any>): EmailMessage {
  return {
    id: msg.id,
    subject: msg.subject || "(no subject)",
    from: msg.from?.emailAddress?.name || "",
    fromEmail: msg.from?.emailAddress?.address || "",
    to: (msg.toRecipients || []).map((r: any) => r.emailAddress?.address || ""),
    cc: (msg.ccRecipients || []).map((r: any) => r.emailAddress?.address || ""),
    body: msg.body?.content || "",
    bodyPreview: msg.bodyPreview || "",
    receivedAt: msg.receivedDateTime || "",
    hasAttachments: msg.hasAttachments || false,
    isRead: msg.isRead || false,
    conversationId: msg.conversationId || "",
    importance: msg.importance || "normal",
  };
}

/**
 * Check if Outlook integration is configured.
 */
export function isOutlookConfigured(): boolean {
  return !!(
    process.env.OUTLOOK_CLIENT_ID &&
    process.env.OUTLOOK_CLIENT_SECRET &&
    process.env.OUTLOOK_TENANT_ID
  );
}

/**
 * Get Outlook config from environment variables.
 */
export function getOutlookConfig(): OutlookConfig | null {
  if (!isOutlookConfigured()) return null;
  return {
    clientId: process.env.OUTLOOK_CLIENT_ID!,
    clientSecret: process.env.OUTLOOK_CLIENT_SECRET!,
    tenantId: process.env.OUTLOOK_TENANT_ID!,
    redirectUri: process.env.OUTLOOK_REDIRECT_URI || "http://localhost:3000/api/auth/outlook/callback",
  };
}
