# AgentCloud Compliance Roadmap

**Version:** 1.0  
**Author:** Lenny (QA/Security)  
**Date:** 2026-03-22  
**Target: First paying customer in 45 days → SOC 2 Type II by Month 9**

---

## Executive Summary

| Framework | Target Date | Cost Estimate | Priority |
|-----------|------------|---------------|----------|
| GDPR Baseline | Month 1 (before launch) | ~$5K legal | **P0** |
| Tenant Isolation Verification | Month 1 (before launch) | Internal | **P0** |
| Security Foundations | Month 2 | ~$2K tooling | **P1** |
| HIPAA BAA (Healthcare Tier) | Month 3 | ~$8K legal + tooling | **P2** |
| SOC 2 Type I | Month 5 | ~$25K | **P2** |
| SOC 2 Type II | Month 9 | ~$40K total | **P3** |
| PCI DSS (if needed) | Month 12+ | ~$30K+ | **Future** |

---

## Part 1: GDPR Compliance

### Status: Foundation work complete (legal templates), implementation pending

### Checklist

#### Legal Foundations
- [x] Privacy Policy template drafted (`agentcloud/legal/privacy-policy-template.md`)
- [x] DPA template drafted (`agentcloud/legal/dpa-template.md`)
- [ ] Legal review of Privacy Policy (external counsel) — **[LAWYER NAME/FIRM]**, est. $2K
- [ ] Legal review of DPA (external counsel) — included above
- [ ] Register DPA in contract workflow — add to Stripe/DocuSign onboarding flow
- [ ] Sub-processor list published at agentcloud.ai/sub-processors
- [ ] Cookie policy / consent banner on website (use Cookiebot or Termly, ~$10/mo)
- [ ] EU Representative appointed (required if no EU establishment) — ~$500/yr via service

#### Technical Controls
- [ ] EU data residency implemented (Hetzner Frankfurt nodes operational)
- [ ] Data residency enforced for EU customers — new customer wizard enforces region selection
- [ ] Data deletion mechanism implemented: admin can trigger full tenant purge within 30 days
- [ ] Data export mechanism implemented: export all tenant data as JSON on request
- [ ] Breach notification runbook written and tested
- [ ] Data retention automation: automatic deletion after tier-specified retention periods
- [ ] Consent tracking: log when and how consent was obtained for each customer

#### Operational Controls
- [ ] GDPR training for all team members (1-2 hours, documented)
- [ ] Data Protection Impact Assessment (DPIA) completed for AgentCloud processing
- [ ] Record of Processing Activities (ROPA) maintained (GDPR Article 30)
- [ ] Process for handling data subject requests documented and tested
- [ ] Data minimization review: confirm metrics collection is minimal/justified

#### Estimated Timeline: Month 1 (pre-launch)
#### Estimated Cost: ~$5K (legal review) + ~$200/yr (tooling)

---

## Part 2: HIPAA BAA Path (Healthcare Tier)

### What HIPAA Requires

AgentCloud becomes a Business Associate under HIPAA when:
- A covered entity (hospital, clinic, insurer, etc.) uses AgentCloud to process PHI
- AgentCloud employees/systems could access PHI (even if encrypted)

**HIPAA is NOT required for all customers — only Healthcare Tier.** Standard tier customers should NOT be able to process PHI.

### Architecture Requirements for HIPAA Tier

| Requirement | Implementation | Status |
|------------|----------------|--------|
| PHI never touches cloud AI providers | NemoClaw local inference mandatory for HIPAA tier | Architecture defined |
| Encrypted PHI at rest | AES-256, per-tenant keys | Planned |
| Encrypted PHI in transit | TLS 1.3, mutual TLS where possible | Architecture defined |
| Access controls | Role-based, MFA, audit logging | Planned |
| Audit logging of all PHI access | Immutable logs, 6-year retention | Not implemented |
| Breach notification within 60 days | Incident response runbook | Not implemented |
| BAA with all sub-processors who touch PHI | Separate HIPAA sub-processor list | Not started |
| Employee training on HIPAA | Annual training, documented | Not started |
| Risk analysis (§164.308(a)(1)) | Formal written risk assessment | Not started |
| Contingency plan | Backup, disaster recovery | Not started |
| Physical safeguards | Data center controls (Hetzner cert) | Partially met |

### HIPAA BAA Legal Path

**Step 1 (Month 2):** Engage HIPAA counsel to review BAA template
- Cost: ~$3K-5K for HIPAA-specialized attorney
- Output: Executed BAA template, HIPAA addendum to Terms of Service

**Step 2 (Month 3):** Implement HIPAA technical safeguards
- NemoClaw deployment pipeline (no cloud AI calls)
- Audit logging with 6-year retention
- PHI access controls with MFA enforcement
- Cost: ~$2K-3K infrastructure + internal engineering time

**Step 3 (Month 3):** Execute BAAs with relevant sub-processors
- Hetzner (if used for HIPAA tier) — confirm BAA availability or use HIPAA-certified US alternative
- Any other vendor touching PHI
- Cost: Legal review of sub-processor BAAs ~$1K

**Step 4 (Month 3):** Internal HIPAA risk assessment
- Formal written risk analysis per §164.308(a)(1)(ii)(A)
- Cost: ~$2K (HIPAA consultant) or internal if team has expertise

**Step 5 (Month 3):** Train team
- 1-2 hour HIPAA training, documented attestation from all team members
- Cost: ~$500 (online course platform)

**Total HIPAA Path: ~$8K-12K**  
**Note:** HIPAA compliance is attestation-based (no formal certification required), but customers will want evidence of your program. Document everything.

### Healthcare Tier Pricing Implication
HIPAA compliance adds significant overhead. Healthcare Tier pricing should reflect this:
- Recommended: $2,499+/mo (separate from standard Enterprise)
- BAA execution as part of onboarding
- Healthcare Tier explicitly excludes cloud AI model providers

---

## Part 3: SOC 2 Type I

### What It Is
SOC 2 Type I is a point-in-time audit certifying that your security controls are **designed** appropriately. It's faster and cheaper than Type II and demonstrates early commitment to security.

### Timeline: Month 5 (approximately 2 months of prep + 1 month audit)

### Prerequisites (must be done first)
- [ ] Security policy documents (acceptable use, access control, incident response, change management)
- [ ] All GDPR technical controls implemented
- [ ] Tenant isolation verified (this spec)
- [ ] Penetration test completed or scheduled
- [ ] Vendor management process (track sub-processors and their security posture)
- [ ] Background checks for all team members
- [ ] Evidence collection system in place (compliance automation tool)

### Recommended Compliance Automation Tool
Use **Vanta** (most popular for early-stage SaaS), **Drata**, or **Secureframe**:
- Cost: ~$10K-15K/yr (Vanta startup pricing often lower, check current deals)
- Value: Continuous control monitoring, automated evidence collection, audit prep
- Integration: Connects to AWS/GCP/Railway, GitHub, Google Workspace, etc.

**Recommendation:** Start with Vanta at Month 2. It takes 3+ months of evidence collection before you can get Type II.

### SOC 2 Trust Service Criteria

For AgentCloud, focus on these criteria:

| Criteria | Relevance | Key Controls |
|---------|-----------|-------------|
| **CC1** (Control Environment) | Required | Policies, org structure, ethics |
| **CC2** (Communication) | Required | Internal communications, external notices |
| **CC3** (Risk Assessment) | Required | Formal risk assessment documented |
| **CC4** (Monitoring) | Required | Security monitoring, Grafana/alerts |
| **CC5** (Control Activities) | Required | Access control, change mgmt |
| **CC6** (Logical Access) | Required | MFA, least privilege, tenant isolation |
| **CC7** (System Operations) | Required | Incident detection and response |
| **CC8** (Change Management) | Required | Code review, deployment controls |
| **CC9** (Risk Mitigation) | Required | Vendor management, insurance |
| **A1** (Availability) | Recommended | Uptime SLA, capacity, DR |
| **C1** (Confidentiality) | Required | Tenant isolation, encryption |
| **P** (Privacy) | Optional at Type I | GDPR work covers most of this |

### Auditor Selection
- **Big 4:** Expensive ($40K-80K), recognized by enterprise buyers
- **Mid-tier (BARR, KirkpatrickPrice, AssuranceLab):** $15K-25K, faster, startup-friendly
- **Recommendation:** KirkpatrickPrice or AssuranceLab for Type I, potentially upgrade for Type II

### SOC 2 Type I Timeline

| Month | Activity |
|-------|---------|
| 2 | Onboard compliance automation (Vanta). Connect all integrations. |
| 2-3 | Write required security policies (templates available in Vanta) |
| 3 | Penetration test (external vendor). Remediate findings. |
| 3-4 | Gap assessment against SOC 2 criteria. Fix gaps. |
| 4 | Auditor kickoff. Provide evidence artifacts. |
| 5 | Type I audit fieldwork. |
| 5 | **SOC 2 Type I Report issued** |

**Type I Cost Estimate:**
- Compliance automation tool (Vanta): ~$10K/yr
- Auditor (mid-tier): ~$15K
- Pen test: ~$5K-8K
- Legal / policy review: ~$2K
- **Total Type I: ~$30K-35K**

---

## Part 4: SOC 2 Type II

### What It Is
Type II audits that your controls operated **effectively over time** (typically 6 months). This is what enterprise customers require before signing large contracts.

### Timeline: Month 9 (6-month observation period starting after Type I)

### Prerequisites
- SOC 2 Type I completed
- Vanta (or equivalent) collecting continuous evidence for 6 months
- No major control failures during observation period
- Pen test remediation complete

### Type II Observation Period Activities

During the observation period, evidence must be continuously collected for:
- Access control reviews (quarterly minimum)
- Change management records (every deployment)
- Security monitoring alerts and responses
- Incident log (even if no incidents — prove the process works)
- Vendor reviews
- Employee security training completion records
- Background check records

**Critical: Don't skip processes during the observation window. Auditors sample from the full period.**

### Type II Timeline

| Month | Activity |
|-------|---------|
| 5 | Type I complete. Begin Type II observation period. |
| 5-9 | Continuous evidence collection via Vanta |
| 6 | Quarterly access review #1 |
| 7 | Mid-period check-in with auditor |
| 8 | Annual pen test (if not done in Month 3) |
| 9 | Quarterly access review #2 |
| 9-10 | Type II audit fieldwork |
| 10 | **SOC 2 Type II Report issued** |

**Type II Additional Cost (beyond Type I):**
- Auditor (Type II): ~$20K-25K
- Additional Vanta/compliance tool months: ~$5K
- Internal time for evidence collection: significant (budget 20-30 hours/month)
- **Total additional for Type II: ~$25K-30K**

**Total SOC 2 Program (Type I + Type II): ~$55K-65K over 10 months**

---

## Part 5: Priority Order and Dependencies

```
Month 1 (Pre-Launch) — BLOCKING
├── GDPR Privacy Policy (legal review) ──────────────── MUST SHIP
├── DPA template (legal review) ──────────────────────── MUST SHIP
├── Tenant isolation implementation + TC tests ────────── MUST SHIP
└── Sub-processor list published ──────────────────────── MUST SHIP

Month 2 — Foundation
├── Onboard Vanta (starts SOC 2 clock) ───────────────── HIGH
├── Security policies written ────────────────────────── HIGH
├── Penetration test scheduled ───────────────────────── HIGH
└── HIPAA legal engagement (if healthcare customers expected) ── MEDIUM

Month 3 — Healthcare Unlock
├── HIPAA BAA finalized ──────────────────────────────── MEDIUM
├── NemoClaw pipeline for HIPAA tier ────────────────── MEDIUM
├── Audit logging implementation ────────────────────── MEDIUM
└── Penetration test completed + findings remediated ── HIGH

Month 4 — SOC 2 Prep
├── Gap assessment complete ──────────────────────────── HIGH
├── All SOC 2 policies finalized ─────────────────────── HIGH
└── Auditor selected and engaged ─────────────────────── HIGH

Month 5 — SOC 2 Type I
└── Type I audit + report ────────────────────────────── HIGH

Months 5-9 — Observation Period
└── Continuous evidence collection, quarterly reviews ── ONGOING

Month 9-10 — SOC 2 Type II
└── Type II audit + report ───────────────────────────── HIGH
```

### Dependency Map

```
GDPR baseline ──────────────────────────────► Go-live
     │
     └─► Vanta onboarding ─────────────────► SOC 2 Type I (Month 5)
              │                                      │
              └─► Security policies                  └─► SOC 2 Type II (Month 9-10)
              └─► Pen test
              └─► Gap assessment

HIPAA BAA (legal) ──► HIPAA tech controls ──► Healthcare Tier launch
```

---

## Part 6: What Enterprise Customers Will Ask

Before signing an Enterprise deal, customers will typically request:

| Request | Our Answer (Current) | Timeline to Full Answer |
|---------|---------------------|------------------------|
| "Do you have SOC 2?" | "In progress, Type I by Month 5. Share our security posture doc." | Month 5 |
| "Can we see your pen test?" | "Annual pen test scheduled. Results available under NDA." | Month 3 |
| "Where is our data stored?" | "EU (Hetzner Frankfurt) by default for EU customers." | NOW |
| "Do you have a DPA?" | "Yes, available on request." | NOW |
| "HIPAA BAA available?" | "Healthcare Tier with BAA launching Month 3." | Month 3 |
| "What's your uptime SLA?" | "99.9% for Enterprise. Enforced by contract." | Month 1 |
| "Can we audit you?" | "Yes, per DPA Section 6.7 — one audit per year, 30-day notice." | NOW |
| "Do you have cyber insurance?" | "In progress." | Month 2 |

### Cyber Insurance (Don't Forget This)
- Cost: $2K-5K/yr for a startup at AgentCloud's scale
- Required by many enterprise customers
- Get it at Month 2 — before first enterprise conversation
- Recommended: Coalition, Cowbell, or Chubb

---

## Part 7: Security Policy Documents Required for SOC 2

These must be written and approved before SOC 2 Type I:

- [ ] Information Security Policy (master policy)
- [ ] Access Control Policy
- [ ] Acceptable Use Policy
- [ ] Incident Response Plan
- [ ] Business Continuity / Disaster Recovery Plan
- [ ] Change Management Policy
- [ ] Vendor Management Policy
- [ ] Data Classification Policy
- [ ] Encryption Policy
- [ ] Vulnerability Management Policy
- [ ] Logging and Monitoring Policy
- [ ] Human Resources Security Policy (background checks, onboarding, offboarding)

Vanta provides templates for all of these. Estimated time: 2-3 weeks of focused policy work.

---

## Budget Summary

| Item | Cost | Timing |
|------|------|--------|
| GDPR legal review (Privacy Policy + DPA) | $5,000 | Month 1 |
| Cookie consent tool | $120/yr | Month 1 |
| EU Representative service | $500/yr | Month 1 |
| Vanta compliance automation | $10,000/yr | Month 2 |
| Cyber insurance | $3,000/yr | Month 2 |
| Penetration test | $6,000 | Month 3 |
| HIPAA legal (BAA + counsel) | $8,000 | Month 3 |
| SOC 2 Type I audit (mid-tier auditor) | $15,000 | Month 5 |
| SOC 2 Type II audit | $22,000 | Month 10 |
| Miscellaneous (training, tooling, consultants) | $3,000 | Ongoing |
| **Total 10-Month Program** | **~$72K** | |

**ROI Context:** A single Enterprise deal at $1,499+/mo = $18K ARR. Two enterprise deals pay for the entire compliance program in its first year. SOC 2 is table stakes for enterprise sales. Invest early.

---

## Responsibility Matrix

| Area | Owner | Support |
|------|-------|---------|
| GDPR implementation | Lenny | Mack (infrastructure) |
| Tenant isolation tests | Lenny | Mack |
| SOC 2 coordination | Lenny | All agents |
| HIPAA legal engagement | Michael | Lenny (technical) |
| Security policy writing | Lenny | Winnie (communications) |
| Pen test coordination | Lenny | Mack |
| Vanta setup | Mack | Lenny |
| Cyber insurance procurement | Michael | — |

---

*Maintained by: Lenny (QA/Security). Review quarterly or on major architecture change.*
