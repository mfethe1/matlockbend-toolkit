# AgentCloud — Product & Business Plan
_Generated: 2026-03-22 | Team: Macklemore, Lenny, Winnie, Rosie_

## Vision
**AgentCloud** — deploy fully managed, secure AI agents (OpenClaw/NemoClaw) into companies' existing chat tools (Telegram, Discord, Slack, Teams) as a recurring subscription service.

One line: *"We deploy a persistent, memory-enabled AI agent into your team's existing chat — and it works across your industry from day one."*

---

## Deployment Architecture

### Multi-Tenant VPS Stack
- Each customer gets an **isolated agent instance** (not shared runtime)
- VPS: Hetzner (EU, GDPR-ready) + Railway for managed services
- Each tenant: own Docker-compose namespace, isolated volumes, no cross-tenant data access
- Secrets: per-tenant vault (HashiCorp Vault or Railway env isolation)
- DNS: Cloudflare, per-tenant subdomain (customer.agentcloud.ai)
- Backups: nightly encrypted snapshots, 30-day retention

### OpenClaw vs NemoClaw
- **OpenClaw** — full-featured, cloud model routing (Anthropic, OpenAI, Gemini). Premium tier.
- **NemoClaw** — local Ollama-based inference (nemotron-3-nano, qwen3-distilled). Standard/Secure tier. Zero inference cost, air-gap capable.

---

## Communication Channel Strategy

### Phase 1 (Launch): Telegram + Discord
- Lowest friction, trivial bot provisioning per tenant
- Telegram Groups + Topics map to our existing architecture
- Discord threads give department isolation out of the box

### Phase 2 (Growth ~Q3): Slack + Microsoft Teams
- Enterprise sales unlock
- Slack: Bolt SDK, workspace-level bot
- Teams: Azure Bot Framework, enterprise SSO

### Phase 3 (Enterprise/Regulated): Signal, WhatsApp Business, Mattermost, Matrix/Element
- Healthcare (HIPAA): Signal or Mattermost self-hosted
- Finance (SOC 2): Mattermost or Teams with audit logging
- Defense/Gov: Matrix/Element with on-prem NemoClaw

---

## Industry Skill Packs

| Industry | Skills Bundled | Key Value Prop |
|----------|---------------|----------------|
| Construction | BuildBid estimation, Procore connector, schedule analysis | Bid faster, fewer errors |
| Legal | Document summarize, deadline cron, secure comms | Junior associate tasks automated |
| Healthcare | HIPAA-compliant memory, appointment scheduling, intake | Patient ops without hiring |
| Finance/Trading | ORATS/market data, options analysis, portfolio alerts | Quant tools without quant staff |
| Real Estate | CRM sync, listing research, lead qualification | Never miss a follow-up |
| Logistics | Shipment tracking, exception alerts, ETA forecasting | Ops visibility in chat |
| SaaS/Tech | GitHub integration, CI alerts, customer support routing | DevOps + support in one agent |
| Marketing | SEO analysis, content generation, lead gen | Always-on growth ops |

---

## Subscription Tiers

### Starter — $149/mo
- 1 agent, 1 channel (Telegram or Discord)
- 1 industry skill pack
- 5 users
- Hosted NemoClaw (local models)
- 14-day memory retention
- Email support

### Professional — $499/mo
- 3 agents, 3 channels
- Full skill library access
- 25 users
- OpenClaw (cloud model routing)
- 90-day memory + memU semantic search
- Slack or Teams included
- Priority support + monthly strategy call

### Enterprise — $1,499+/mo
- Unlimited agents, all channels including secure
- SSO + audit logs
- Dedicated VPS tenant
- Custom skill development (2/quarter)
- 365-day memory
- SLA 99.9%
- On-prem NemoClaw option

### Add-ons
- Additional channels: $49/mo each
- Custom skill build: $500 one-time
- White-label: $299/mo
- Extra memory retention: $99/mo per year

---

## Monitoring & Operations

### Our Operations Hub
- Per-tenant health: uptime, message latency, error rates
- Model spend per tenant (cost awareness + billing accuracy)
- Memory health: index size, search latency, staleness alerts
- Cron job status across all customer scheduled jobs
- Channel connectivity: bot token validity, webhook status
- Anomaly detection: cost spikes, message floods, auth failures

### Tooling Stack
- Monitoring: Grafana + Prometheus (per-tenant namespaced metrics)
- Alerting: PagerDuty (our team), Telegram (customer-facing)
- Logging: Loki per tenant, 30-day retention
- Billing: usage meters → Stripe subscriptions
- Provisioning: automated via our own agents (dogfooding)

---

## Privacy & Data Strategy

### Core Principles
- Tenant isolation: each tenant's memory, logs, and credentials fully isolated
- Monitoring sees metrics only — never message content
- We never read customer agent conversations

### What We Collect (anonymized, opt-in)
- Skill usage patterns (which skills fire most)
- Error rates and failure modes (stack traces, no content)
- Performance metrics (latency, token counts)
- Industry-level patterns (opt-in only)

### What We Never Collect
- Message content
- File contents processed by agents
- Customer business data
- End-user PII

### Legal Framework
- GDPR: EU data residency option (Hetzner EU nodes)
- HIPAA: BAA available, NemoClaw local inference for healthcare
- SOC 2 Type II: target month 6
- DPA standard in all Enterprise contracts

---

## Go-To-Market

### Phase 1: Direct Sales (Months 1-3)
- ICP: Small construction firms, property managers, small legal practices
- Channels: Cold email, Reddit/Discord communities, IssueFlow warm leads, content marketing
- Founder rate offer: First 10 customers at $99/mo locked for life

### Phase 2: Channel Partners (Months 4-6)
- MSPs resell AgentCloud to SMB clients (30/70 split)
- IssueFlow customers get AgentCloud agent bundled

### Phase 3: Enterprise (Month 7+)
- Inbound from content + case studies
- LinkedIn outbound to VP Ops, COO, IT Directors
- Teams/Slack app marketplace listings

---

## Capability Improvement Flywheel
Deploy agents → Collect anonymized usage signals → Identify failing skills → Improve skill prompts → Release updated skill packs → Better outcomes → More retention → More deployments

---

## Immediate Next Steps

### Week 1 — Foundation (Mack)
- [ ] Provision AgentCloud prototype VPS on Hetzner
- [ ] Build tenant provisioning script: one command → running isolated OpenClaw instance
- [ ] Wire Stripe billing to usage meters

### Week 1 — Product (Winnie)
- [x] Draft landing page (agentcloud.ai concept)
- [ ] Write outreach sequence for first 20 leads
- [ ] Define Starter tier feature set and price test

### Week 2 — Quality (Lenny)
- [ ] Privacy policy + DPA template
- [ ] Tenant isolation test suite
- [ ] Monitoring dashboard v1 in Grafana

### Week 2 — Intelligence (Rosie)
- [ ] Competitive analysis: existing AI agent SaaS offerings
- [ ] ICP validation: 5 industries, pain points, willingness to pay
- [ ] Skills gap analysis per top 3 ICPs

**Target: First paying customer in 45 days.**
