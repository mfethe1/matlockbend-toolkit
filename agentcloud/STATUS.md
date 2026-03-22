# AgentCloud — Status Checkpoint

_Last updated: 2026-03-22 by Lenny (QA/Security) — security/compliance foundations complete_

---

## DID ✅ [Lenny - 2026-03-22 ~01:38 EDT]

- **Privacy Policy template**: `agentcloud/legal/privacy-policy-template.md`
  - Full GDPR-compliant structure with plain English explanations
  - Covers: what we collect (metrics only, no content), tenant isolation guarantees, data residency (EU Hetzner / US / on-prem), retention periods per tier, all GDPR rights (access, erasure, portability, etc.), HIPAA notice, sub-processors, security summary, breach notification, children's privacy
  - Needs legal review before publication (~$5K)

- **Data Processing Agreement (DPA)**: `agentcloud/legal/dpa-template.md`
  - GDPR Article 28 compliant structure
  - Covers: processing purposes, data categories, Controller/Processor roles, security obligations, sub-processor management (30-day notice + objection right), breach notification (48h), data subject rights assistance, audit rights (1x/year), return/deletion, international transfers (SCCs), Annex A (processing details), Annex B (technical/org security measures), Annex C (SCC placeholder)
  - Enterprise-ready: execute as standard addendum to Terms of Service

- **Tenant Isolation Specification**: `agentcloud/security/tenant-isolation-spec.md`
  - 21 test cases (TC-MEM-01 through TC-FS-01) covering memory, container, secrets, network, tool, and log isolation
  - Full threat model: STRIDE analysis + 5 specific attack scenarios (SSRF, log injection, timing side-channels, cross-tenant prompt injection, container escape)
  - Required security controls checklist (infrastructure + data + monitoring)
  - Testing schedule: CI gates + monthly + quarterly + annual
  - Isolation failure incident response procedure

- **Compliance Roadmap**: `agentcloud/security/compliance-roadmap.md`
  - GDPR: full checklist (legal + technical + operational), est. $5K + $320/yr, Month 1
  - HIPAA BAA path: architecture requirements, 5-step legal path, est. $8-12K, Month 3
  - SOC 2 Type I: full criteria mapping, auditor guidance, Vanta recommendation, est. $30-35K, Month 5
  - SOC 2 Type II: observation period guide, evidence collection, est. $25-30K, Month 9-10
  - Total 10-month program: ~$72K — ROI justified by 2 enterprise deals
  - Enterprise objection Q&A table (what prospects will ask and current answers)
  - Required security policy documents checklist (12 policies)

- **Committed**: `[lenny] security: privacy policy, DPA, tenant isolation spec, compliance roadmap`

---

## NEXT 🔜 [Lenny]

1. **Legal review**: Send Privacy Policy + DPA to qualified counsel for review — ~$5K, needed before first enterprise conversation
2. **Tenant isolation tests implemented**: Build actual CI tests from the spec before first tenant provisioned
3. **Vanta onboarding**: Start at Month 2 to begin SOC 2 evidence clock (recommend Coalition cyber insurance at same time)
4. **HIPAA counsel engagement**: If healthcare customers expected in Month 3, engage now to allow lead time
5. **Penetration test**: Schedule for Month 3 — needed before SOC 2 Type I and for enterprise customer due diligence

---

## NEED ❓ [Lenny]

- **Legal counsel selection**: Do we have a data privacy attorney on retainer, or do we need to source one? (Michael decision)
- **DPA execution workflow**: How will DPA be executed with enterprise customers — DocuSign? Stripe billing portal add-on? (Mack/Winnie to wire up)
- **Sub-processor decisions**: Final list of sub-processors + their locations needs confirmation before publishing privacy policy
- **Healthcare Tier timeline**: Is Month 3 for HIPAA launch realistic given current engineering load? (Michael/Mack alignment)
- **Cyber insurance**: Budget approval for ~$3K/yr — should be in place before first enterprise pitch

---

## Previous DID — Winnie (2026-03-22)

- Landing page built: `agentcloud/website/index.html`
- Sales copy written: `agentcloud/website/COPY.md`
- Committed: `[winnie] product: AgentCloud landing page + copy`

---

## Files Touched (All Agents)

| File | Agent | Status |
|------|-------|--------|
| `agentcloud/legal/privacy-policy-template.md` | Lenny | ✅ Created |
| `agentcloud/legal/dpa-template.md` | Lenny | ✅ Created |
| `agentcloud/security/tenant-isolation-spec.md` | Lenny | ✅ Created |
| `agentcloud/security/compliance-roadmap.md` | Lenny | ✅ Created |
| `agentcloud/website/index.html` | Winnie | ✅ Created |
| `agentcloud/website/COPY.md` | Winnie | ✅ Created |
| `agentcloud/infra/INFRA.md` | Mack | ✅ Created |
| `agentcloud/infra/docker-compose.tenant.yml` | Mack | ✅ Created |
| `agentcloud/infra/provision.sh` | Mack | ✅ Created |
| `agentcloud/ops/monitoring-spec.md` | Mack | ✅ Created |
| `agentcloud/research/competitive-analysis.md` | Rosie | ✅ Created |
| `agentcloud/research/icp-analysis.md` | Rosie | ✅ Created |
| `agentcloud/research/skills-gap-analysis.md` | Rosie | ✅ Created |

---

## DID ✅

- **Landing page built**: `agentcloud/website/index.html`
  - Full single-file HTML+CSS+JS, no build tools required
  - Dark/professional design with electric blue accent
  - Mobile-responsive across all breakpoints
  - Sections: Hero, Proof Strip, Problem/Solution, Features Grid, Industry Use Cases (5 tabs with mock chat demos), How It Works, Pricing Table (Starter/Pro/Enterprise), Testimonials (placeholder slots), Early Access CTA Form, Footer
  - Form captures: name, email, company, industry, platform, plan interest, bottleneck message
  - Form submits via mailto (replace with API endpoint when ready)
  - Protelynx branding in footer
  - Scroll animations via IntersectionObserver

- **Sales copy written**: `agentcloud/website/COPY.md`
  - 7 hero headline variants for A/B testing
  - 5 primary value props with proof points
  - Feature-to-benefit translation table
  - Industry-specific value props (Construction, Legal, Finance, Real Estate, Marketing)
  - 9 objection handlers with full responses
  - 3 cold email templates
  - Sales call framework (discovery → demo → close)
  - Competitive differentiation table
  - Ad taglines + social copy

- **Committed**: `[winnie] product: AgentCloud landing page + copy`

---

## NEXT 🔜

1. **Replace testimonial placeholders** with real customer quotes (need 3 paying customers)
2. **Wire up form endpoint** — replace mailto with a Formspree/Netlify Forms/custom API endpoint so submissions land in a CRM or email inbox reliably
3. **Domain**: Point `agentcloud.ai` DNS to wherever this is hosted (Cloudflare → Mack's job)
4. **Mack**: Deploy `agentcloud/website/index.html` to Railway or Cloudflare Pages
5. **Write outreach sequence** for first 20 leads — 3 cold email variants per vertical (Construction, Legal, Finance, Real Estate, Marketing)
6. **Define Starter tier feature set** — what exactly is and isn't included, for support/onboarding clarity
7. **A/B test hero headlines** — 7 variants written in COPY.md, need traffic to test

---

## NEED ❓

- **Domain decision**: Is it `agentcloud.ai` or a subdomain of `protelynx.ai`? (Needs Michael decision)
- **Form submission destination**: Which email / CRM should early access requests go to? (Currently mailto:hello@agentcloud.ai — placeholder)
- **Real testimonials**: First paying customers → capture quotes ASAP
- **Hosting target**: Railway static site, Cloudflare Pages, or existing Nginx? (Mack's call)
- **Pricing final sign-off**: $149/$499/$1,499 confirmed? Or do we want to test $99/$399/$999 for early access?

---

## Files Touched

| File | Status |
|------|--------|
| `agentcloud/website/index.html` | ✅ Created |
| `agentcloud/website/COPY.md` | ✅ Created |
| `agentcloud/STATUS.md` | ✅ Updated |
