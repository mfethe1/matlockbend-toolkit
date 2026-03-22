import OPENAPI_SPEC_RAW from "./agentic-openapi.json";

export const BUILD_BID_SITE_URL =
  process.env.NEXT_PUBLIC_APP_URL?.replace(/\/$/, "") ||
  process.env.NEXT_PUBLIC_SITE_URL?.replace(/\/$/, "") ||
  "https://buildbid.app";

export const BUILD_BID_OPEN_API_URL = `${BUILD_BID_SITE_URL}/openapi.json`;
export const BUILD_BID_LLMS_URL = `${BUILD_BID_SITE_URL}/llms.txt`;
export const BUILD_BID_LLMS_FULL_URL = `${BUILD_BID_SITE_URL}/llms-full.txt`;
export const BUILD_BID_AGENTS_DISCOVERY_URL = `${BUILD_BID_SITE_URL}/.well-known/agents.json`;

export const OPENAPI_SPEC = OPENAPI_SPEC_RAW;

export const AGENTIC_ENDPOINTS = [
  { path: "/api/agent", purpose: "Run an agent turn for a selected estimate" },
  { path: "/api/agent/chat", purpose: "Converse with agent tools (line-item edits, clarifications)" },
  { path: "/api/agent/jobs", purpose: "Submit and inspect background automation jobs" },
  { path: "/api/voice-estimate", purpose: "Generate estimates from voice transcripts" },
  { path: "/api/upload", purpose: "Upload blueprints / specs / photos for extraction" },
  { path: "/api/upload/presign", purpose: "Generate direct-upload URLs for large files" },
  { path: "/api/upload/batch", purpose: "Submit multiple uploads in one request" },
  { path: "/api/estimates", purpose: "List authenticated user estimates and credits" },
  { path: "/api/estimate/{id}", purpose: "Read, update, or delete an estimate" },
  { path: "/api/estimate/{id}/proposal", purpose: "Generate client-ready proposal payload" },
  { path: "/api/estimate/{id}/approval", purpose: "Get or submit approval artifacts" },
  { path: "/api/estimate/{id}/markup", purpose: "Read and adjust estimate markups" },
  { path: "/api/estimate/{id}/export", purpose: "Export estimate JSON for downstream systems" },
  { path: "/api/share/{estimateId}", purpose: "Create or fetch a share view token" },
  { path: "/api/market-data", purpose: "Pull locality multipliers and market pricing hints" },
  { path: "/api/rfi", purpose: "Generate draft RFIs from conflict detection inputs" },
  { path: "/api/rfi-draft", purpose: "Create concise RFI drafts for a conflict list" },
  { path: "/api/nic-scan", purpose: "Generate NIC scope-risk summaries" },
  { path: "/api/review-estimate", purpose: "Run local heuristic review checks" },
  { path: "/api/review-council", purpose: "Run async AI council review pass" },
  { path: "/api/3d/generate", purpose: "Create GLB model from blueprint/photo input" },
  { path: "/api/3d/qa", purpose: "Run model QA and sanity scoring" },
  { path: "/api/vision/image-to-3d", purpose: "Vision pipeline to 3D model candidates" },
  { path: "/api/vision/site-to-3d", purpose: "Site-capture to 3D reconstruction" },
  { path: "/api/itb/invites", purpose: "Create/read ITB invitation links" },
  { path: "/api/itb/invites/{token}", purpose: "Resolve one-time invitation token" },
  { path: "/api/itb/submissions", purpose: "List or submit ITB proposal responses" },
  { path: "/api/stripe/checkout", purpose: "Create one-time credit checkout session" },
  { path: "/api/stripe/subscribe", purpose: "Create subscription checkout session" },
  { path: "/api/stripe/webhook", purpose: "Receive Stripe lifecycle events" },
];

export const LLMS_TXT = `# BuildBid

BuildBid is an AI-native construction estimating platform for commercial contractors.

## Capabilities
- Blueprint parsing + spec conflict detection
- Voice-to-estimate generation
- Line-item governance, approval flow, and proposal export
- 3D conversion and photo-based extraction workflows
- ITB/invite and proposal tooling
- Agent tooling endpoints for autonomous workflows
- Pricing and market-data enrichment

## Resources
- ${BUILD_BID_SITE_URL}
- ${BUILD_BID_OPEN_API_URL}
- ${BUILD_BID_LLMS_FULL_URL}
- ${BUILD_BID_AGENTS_DISCOVERY_URL}
- ${BUILD_BID_SITE_URL}/api/agent
- ${BUILD_BID_SITE_URL}/api/agent/chat
- ${BUILD_BID_SITE_URL}/api/voice-estimate
- ${BUILD_BID_SITE_URL}/api/agent/jobs
- ${BUILD_BID_SITE_URL}/api/health
- ${BUILD_BID_AGENTS_DISCOVERY_URL}

## Authentication and Access
- Web sessions use Supabase auth cookies.
- Programmatic use is supported via Authorization: Bearer <token>.
- Some endpoints are admin-only and return 403 for unauthorized roles.

## API Discovery
- OpenAPI: ${BUILD_BID_OPEN_API_URL}
- Agent manifest: ${BUILD_BID_AGENTS_DISCOVERY_URL}

## Key Endpoints
${AGENTIC_ENDPOINTS.map((e) => `- ${e.path} — ${e.purpose}`).join("\n")}
`;

export const LLMS_FULL_TXT = `# BuildBid LLMs Discovery (llms-full.txt)

BuildBid provides machine-consumable entry points for AI agents and automation clients.

BuildBid ingests plans, images, and voice notes and turns them into bid-ready estimate data.
Core building blocks include extraction confidence scoring, markups, approval workflows,
proposal generation, and external systems integration points.

OpenAPI: ${BUILD_BID_OPEN_API_URL}

Agent Discovery
- /.well-known/agents.json details tool-level affordances and auth defaults.
- llms.txt provides a concise index.

Endpoint Reference (selected)
${AGENTIC_ENDPOINTS.map((e) => `### ${e.path}\n- ${e.purpose}`).join("\n")}

## Authentication Notes
- Web authentication can use browser cookies (Supabase).
- API calls should use Authorization: Bearer <token> where supported.
- If a route is unauthenticated, it returns 401.
- Long-running/side-effect routes return 400/402/413 with actionable error text.

## Typical Agent Workflows
1. Use /api/upload to ingest source docs.
2. Poll /api/estimates and /api/estimate/{id} for generated state.
3. Use /api/agent or /api/agent/chat for tool-driven edits and recommendations.
4. Run /api/review-estimate or /api/review-council for governance checks.
5. Publish with /api/estimate/{id}/approval, /api/estimate/{id}/export, and /api/share/{estimateId}.

## Rate, safety, and retries
- Prefer idempotent payloads where possible.
- Handle transient 5xx and timeout errors with exponential retry + jitter.
- Respect 402/403/503 semantics for credits or configuration limits.
- Log and persist request IDs when available.
`;

export const AGENTS_MANIFEST = {
  schemaVersion: "1.0",
  name: "buildbid.agent",
  displayName: "BuildBid Agent API",
  description: "Machine-actionable endpoints for AI estimation workflows in construction bidding.",
  homepage: BUILD_BID_SITE_URL,
  apiBase: `${BUILD_BID_SITE_URL}/api`,
  openapi: {
    url: BUILD_BID_OPEN_API_URL,
  },
  contact: {
    supportEmail: "support@buildbid.app",
    docs: BUILD_BID_SITE_URL,
  },
  auth: {
    type: "bearer",
    header: "Authorization",
    notes:
      "Most write operations require Supabase session or bearer token. Read docs and use 401/403 for exact auth failures.",
  },
  capabilities: {
    supportsStreaming: false,
    supportsJobs: true,
    supportsBackgroundWorkflow: true,
    supports3D: true,
    supportsRfiGeneration: true,
  },
  tools: [
    {
      name: "agent_chat",
      description: "Run AI tool loop against a target estimate",
      endpoint: "/api/agent/chat",
      method: "POST",
      input: {
        estimateId: "string",
        message: "string",
        history: "optional array",
      },
    },
    {
      name: "agent_job",
      description: "Submit background job for asynchronous processing",
      endpoint: "/api/agent/jobs",
      method: "POST",
      input: {
        type: "document_extraction|full_validation|price_check|...",
        estimateId: "optional string",
        input: "optional object",
      },
    },
    {
      name: "upload_documents",
      description: "Upload plan/spec files for extraction",
      endpoint: "/api/upload",
      method: "POST",
      input: {
        files: "multipart/form-data file[]",
      },
    },
    {
      name: "generate_estimate_from_voice",
      description: "Generate estimate from spoken transcript",
      endpoint: "/api/voice-estimate",
      method: "POST",
      input: {
        transcript: "string",
      },
    },
    {
      name: "build_3d_from_media",
      description: "Convert media into GLB/mesh candidate",
      endpoint: "/api/3d/generate",
      method: "POST",
      input: {
        imageBase64: "string",
        imageUrl: "string",
        provider: "optional",
      },
    },
    {
      name: "generate_rfi",
      description: "Create RFI text from conflict signal",
      endpoint: "/api/rfi",
      method: "POST",
      input: {
        conflict_type: "SPEC_CONTRADICTION | NIC_RISK",
        item_description: "string",
        blueprint_ref: "string",
        spec_ref: "string",
        project_name: "string",
      },
    },
  ],
};
