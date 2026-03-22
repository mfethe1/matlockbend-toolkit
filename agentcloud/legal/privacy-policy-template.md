# AgentCloud Privacy Policy

**Effective Date:** [DATE]  
**Last Updated:** [DATE]  
**Version:** 1.0

---

## Who We Are

AgentCloud is operated by [COMPANY LEGAL NAME], a [STATE/COUNTRY] company ("AgentCloud," "we," "us," or "our"). We provide AI agent deployment services that integrate into your team's existing communication tools (Telegram, Discord, Slack, Microsoft Teams, and others).

**Contact:**  
[COMPANY LEGAL NAME]  
[ADDRESS]  
privacy@agentcloud.ai

---

## 1. What This Policy Covers

This Privacy Policy explains how AgentCloud collects, uses, stores, and protects information when you use our services. It applies to:

- Our website (agentcloud.ai and subdomains)
- Our customer dashboard and admin interface
- The AI agent infrastructure we deploy on your behalf
- Communications with our support team

**This policy does NOT govern** the data your deployed agents process on your behalf. That's covered by our [Data Processing Agreement (DPA)](#), which all Enterprise customers execute separately.

---

## 2. The Short Version (Plain English)

- **We don't read your conversations.** Your agents' message content is yours. We never read it, analyze it, or use it.
- **We collect platform metrics, not content.** We see that your agent handled 50 requests today — not what those requests said.
- **Your data stays in your region.** EU customers get EU-only infrastructure. We don't silently move your data across borders.
- **You can delete everything.** Request deletion and we purge your data within 30 days.
- **We don't sell your data.** Ever. To anyone.

---

## 3. Information We Collect

### 3.1 Account Information
When you sign up, we collect:
- Name and email address (account holder)
- Company name and billing address
- Payment information (processed by Stripe — we never see raw card numbers)
- Communication channel credentials (bot tokens, webhook URLs) — stored encrypted, used only to operate your agents

### 3.2 Platform Metrics (Operational Data)
To operate and improve our service, we collect anonymized metrics:
- Request counts per agent (e.g., "100 requests today") — no content
- Response latency and error rates
- AI model token usage (for billing accuracy)
- Memory index size and search latency
- Skill activation frequency (e.g., "research skill used 20x") — no content
- Cron job execution status (success/failure timestamps)
- Channel connectivity status (bot alive/dead)

**What we explicitly do NOT collect from agent activity:**
- Message content (what your users say to agents)
- File contents processed by agents
- Documents, spreadsheets, or attachments
- Customer business data of any kind
- Personal data of your end-users (beyond what you explicitly send in API calls)

### 3.3 Usage Analytics (Website)
On our website and dashboard, we use privacy-respecting analytics to understand:
- Pages visited and time spent
- Browser type and general location (country-level)
- Referral sources (how you found us)

We use [ANALYTICS PROVIDER — e.g., Plausible or Fathom] which does not use cookies and does not build user profiles.

### 3.4 Support Communications
If you contact us, we retain that communication to resolve your issue and improve our service. We don't share support communications with third parties except as required to resolve your issue (e.g., sharing a log snippet with a cloud provider's support team with your permission).

---

## 4. How We Use Your Information

| Purpose | Legal Basis (GDPR) | Data Used |
|---------|-------------------|-----------|
| Providing the service | Contract performance | Account info, credentials |
| Billing and invoicing | Contract performance | Usage metrics, payment info |
| Security and fraud prevention | Legitimate interest | Metrics, access logs |
| Service improvement | Legitimate interest | Anonymized metrics |
| Legal compliance | Legal obligation | As required |
| Marketing (with consent) | Consent | Email, usage patterns |

We will never use your data for purposes incompatible with those listed above without obtaining fresh consent.

---

## 5. Tenant Isolation

**Each customer is a fully isolated tenant.** This is architectural, not just policy:

- Your agents run in their own Docker namespace
- Your memory database is a separate volume, inaccessible to other tenants
- Your credentials and secrets are stored in a per-tenant vault
- Your logs are partitioned under your tenant ID in our logging system
- Our monitoring infrastructure reads metrics (counts, rates) — it has no access to agent conversation data or memory contents

No AgentCloud employee can read another customer's agent conversations. Our internal tooling does not expose cross-tenant data views. This is enforced at the infrastructure level.

---

## 6. Data Residency

We offer regional data residency:

| Region | Infrastructure | Default For |
|--------|---------------|-------------|
| EU (Frankfurt) | Hetzner Cloud | EU customers |
| US (Ashburn, VA) | [US Provider] | US customers |
| Custom / On-Prem | Customer-provided | Enterprise w/ NemoClaw |

**EU customers:** All data is stored and processed within the EU. We do not transfer EU customer data to US servers. Our EU infrastructure is GDPR-compliant and located within Hetzner's Frankfurt data center.

**On-Premises (NemoClaw):** Enterprise customers can run NemoClaw (local inference) entirely on their own infrastructure. In this configuration, AI inference never leaves your network. AgentCloud's operational access is limited to metrics endpoints only.

---

## 7. Data Retention

| Data Type | Retention Period | Deletion |
|-----------|-----------------|----------|
| Agent memory (Starter) | 14 days | Automatic |
| Agent memory (Professional) | 90 days | Automatic |
| Agent memory (Enterprise) | 365 days (configurable) | On request |
| Operational metrics | 30 days | Automatic |
| Billing records | 7 years | Per legal requirement |
| Support communications | 2 years | On request (where legally permitted) |
| Account data | Duration of contract + 90 days | On cancellation + request |

When you cancel your account, we retain your data for 90 days to support potential reactivation, then delete it permanently. You can request immediate deletion by emailing privacy@agentcloud.ai.

---

## 8. Your Rights (GDPR and Beyond)

If you are in the EU/EEA, UK, or California, you have the following rights:

### Right to Access
Request a copy of all personal data we hold about you. We'll respond within 30 days.

### Right to Rectification
Ask us to correct inaccurate information. We'll fix it promptly.

### Right to Erasure ("Right to Be Forgotten")
Request deletion of your personal data. We'll delete within 30 days, subject to legal retention requirements (e.g., billing records).

### Right to Restriction
Ask us to stop processing your data while you contest its accuracy or object to its use.

### Right to Data Portability
Request your data in a machine-readable format (JSON). We'll provide it within 30 days.

### Right to Object
Object to processing based on legitimate interests. We'll review and respond within 30 days.

### Right to Withdraw Consent
If processing is based on consent (e.g., marketing emails), you can withdraw at any time via the unsubscribe link or by emailing us.

### How to Exercise Your Rights
Email privacy@agentcloud.ai with "Privacy Request" in the subject line. We'll verify your identity and respond within 30 days. No fees charged.

**Supervisory Authority:** If you are in the EU and believe we are mishandling your data, you have the right to lodge a complaint with your national data protection authority (e.g., BfDI in Germany, CNIL in France, ICO in UK).

---

## 9. HIPAA Notice

AgentCloud offers a **Healthcare Tier** designed for HIPAA-compliant deployments. This tier includes:

- NemoClaw local inference (Protected Health Information never leaves your network)
- Business Associate Agreement (BAA) available upon request
- HIPAA-aligned audit logging
- Encrypted memory with healthcare-grade key management
- Restricted sub-processor list (no PHI touches non-BAA-covered processors)

**Standard AgentCloud tiers are NOT HIPAA-configured by default.** If you are a covered entity or business associate handling PHI, you must sign a BAA with us and use the Healthcare Tier before processing any PHI with AgentCloud. Contact hipaa@agentcloud.ai to initiate.

---

## 10. Sub-Processors

We use the following third-party processors who may handle your data:

| Sub-Processor | Purpose | Location | GDPR Safeguard |
|---------------|---------|----------|----------------|
| Hetzner Cloud | EU infrastructure hosting | Germany | EU (no transfer) |
| [US Cloud Provider] | US infrastructure hosting | United States | SCCs |
| Stripe | Payment processing | United States | SCCs |
| [Email Provider] | Transactional email | [Location] | [Safeguard] |
| [Analytics Provider] | Website analytics | [Location] | Privacy-preserving |

We maintain an up-to-date sub-processor list at agentcloud.ai/sub-processors. Enterprise customers are notified of sub-processor changes 30 days in advance and may object.

**AI Model Providers (Cloud Tier Only):** When using OpenClaw (cloud routing), your agents make calls to AI providers (Anthropic, OpenAI, Google). These calls are governed by those providers' terms. We pass only the content of individual requests — no metadata linking requests to your account is sent. Customers requiring data isolation from AI providers should use the NemoClaw local inference tier.

---

## 11. Security

We implement industry-standard security measures:

- **Encryption in transit:** TLS 1.3 on all connections
- **Encryption at rest:** AES-256 for all stored data including memory and credentials
- **Secrets management:** Per-tenant vaults (HashiCorp Vault or Railway secrets isolation)
- **Access control:** Role-based access, MFA required for all AgentCloud staff
- **Audit logging:** All administrative access to infrastructure is logged
- **Penetration testing:** Annual third-party pen tests (reports available to Enterprise customers under NDA)
- **Incident response:** 72-hour breach notification (GDPR-compliant), see Section 12

---

## 12. Breach Notification

In the event of a personal data breach:

- We will notify affected customers within **72 hours** of becoming aware (GDPR requirement)
- Notification will include: nature of the breach, categories of data affected, likely consequences, measures taken or proposed
- Where legally required, we will notify the relevant supervisory authority
- We maintain an incident response plan and conduct annual drills

---

## 13. Children's Privacy

AgentCloud services are intended for business use by adults (18+). We do not knowingly collect personal data from minors. If you believe a minor has provided data through our service, contact privacy@agentcloud.ai and we will delete it promptly.

---

## 14. Changes to This Policy

We'll notify you of material changes:
- 30 days advance notice via email for Enterprise customers
- 14 days advance notice via email for Professional/Starter customers
- In-app notification upon next login
- Updated "Last Updated" date at the top of this policy

Continued use after the effective date constitutes acceptance.

---

## 15. Contact

**Privacy questions:** privacy@agentcloud.ai  
**HIPAA inquiries:** hipaa@agentcloud.ai  
**Security disclosures:** security@agentcloud.ai (PGP key available on request)  
**DPA requests:** legal@agentcloud.ai  
**EU Representative:** [NAME/ENTITY], [EU ADDRESS] (if applicable)  

---

*This template was prepared for AgentCloud and should be reviewed by qualified legal counsel before publication. Laws vary by jurisdiction and may require modifications based on your specific business operations.*
