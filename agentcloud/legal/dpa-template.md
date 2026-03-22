# Data Processing Agreement (DPA)

**Between:**  
[CUSTOMER LEGAL NAME] ("Controller" or "Customer")  
[CUSTOMER ADDRESS]  

**And:**  
[AGENTCLOUD COMPANY LEGAL NAME] ("Processor" or "AgentCloud")  
[AGENTCLOUD ADDRESS]  

**Effective Date:** [DATE]  
**Master Agreement:** This DPA supplements the AgentCloud Terms of Service / Master Subscription Agreement dated [DATE] ("Agreement").

---

## Recitals

WHEREAS, Customer wishes to use AgentCloud's AI agent deployment services ("Services");  

WHEREAS, in providing the Services, AgentCloud will process personal data on behalf of Customer as a data processor within the meaning of applicable data protection law;  

WHEREAS, the parties wish to establish the terms governing such processing in compliance with Regulation (EU) 2016/679 (GDPR) Article 28 and other applicable law;  

NOW THEREFORE, the parties agree as follows:

---

## 1. Definitions

**"Applicable Data Protection Law"** means GDPR and any other applicable data protection or privacy laws, including UK GDPR, CCPA, and sector-specific regulations (HIPAA if applicable).

**"Controller"** means the entity that determines the purposes and means of processing personal data. For this DPA, Customer is the Controller.

**"Data Subject"** means an identified or identifiable natural person whose personal data is processed.

**"Personal Data"** means any information relating to an identified or identifiable natural person as defined under Applicable Data Protection Law.

**"Processing"** means any operation performed on personal data, including collection, recording, storage, use, disclosure, erasure, or destruction.

**"Processor"** means an entity that processes personal data on behalf of the Controller. For this DPA, AgentCloud is the Processor.

**"Sub-Processor"** means any third party engaged by AgentCloud to assist in processing Customer's personal data.

**"Security Incident"** means any confirmed unauthorized access, disclosure, use, or destruction of Customer's personal data.

---

## 2. Scope and Role of the Parties

2.1 AgentCloud processes personal data solely on behalf of Customer, only for the purposes described in this DPA and the Agreement, and only on Customer's documented instructions.

2.2 Customer is the Controller. Customer determines what personal data is processed through the Services and for what purposes.

2.3 **AgentCloud acts only as a Processor, not a Controller**, with respect to Customer's data. AgentCloud's operational monitoring collects only anonymized metrics (request counts, error rates, latency) — not the content of agent communications. Content processing occurs solely within the tenant's isolated environment under Customer's control.

2.4 If AgentCloud believes a Customer instruction violates Applicable Data Protection Law, AgentCloud will promptly notify Customer in writing.

---

## 3. Subject Matter and Duration of Processing

**Subject matter:** Deployment and operation of AI agents integrated into Customer's communication platforms, including memory storage and retrieval for those agents.

**Duration:** The term of the Agreement. Upon expiration or termination, Section 11 (Return and Deletion) applies.

**Nature of processing:** Automated processing of personal data to facilitate AI agent responses; storage in vector memory database; semantic search and retrieval; logging for operational purposes.

---

## 4. Categories of Data Subjects and Personal Data

### 4.1 Data Subjects
The following categories of data subjects may be involved, as determined by Customer:
- Customer's employees and internal users interacting with deployed agents
- Customer's end customers interacting with customer-facing agents
- Third parties whose information is referenced in agent conversations
- Any other individuals whose data Customer chooses to process through the Services

### 4.2 Categories of Personal Data

| Category | Examples | Typical Use |
|----------|---------|-------------|
| Identity data | Names, usernames | Agent context, memory |
| Contact data | Email, phone | Agent task execution |
| Professional data | Job titles, org structure | Business context |
| Communication data | Messages, queries to agents | Core service delivery |
| Business data | Customer business information Customer submits | Agent knowledge base |
| Special Categories (if applicable) | Health data, financial data — only if Customer chooses to process | Requires explicit consent and appropriate safeguards |

### 4.3 Special Categories
Customer shall not process special category data (GDPR Article 9) through the Services without:
(a) Notifying AgentCloud in advance
(b) Executing any additional agreements required (e.g., HIPAA BAA for health data)
(c) Ensuring appropriate legal basis exists for such processing

---

## 5. Processing Purposes and Instructions

5.1 AgentCloud processes personal data only:
- To deploy, operate, and maintain the AI agents as configured by Customer
- To provide memory storage and retrieval enabling agent continuity
- To execute integrations and automated tasks configured by Customer
- To monitor service health via anonymized metrics (no content access)
- As otherwise instructed by Customer in writing

5.2 AgentCloud will not process personal data for its own purposes, for training AI models on Customer data, or for any purpose not authorized by Customer.

5.3 These instructions are provided via: Customer's configuration of the Services, written communications with Customer's designated administrators, and terms of the Agreement.

---

## 6. AgentCloud's Obligations

### 6.1 Processing Only on Instructions
AgentCloud will process personal data only on Customer's documented instructions. If Applicable Data Protection Law requires AgentCloud to process data otherwise, AgentCloud will inform Customer unless prohibited by law.

### 6.2 Confidentiality
AgentCloud ensures that all personnel authorized to process Customer's personal data are bound by appropriate confidentiality obligations. AgentCloud's internal monitoring systems do not expose agent conversation content to any AgentCloud personnel.

### 6.3 Security
AgentCloud implements and maintains technical and organizational security measures as described in Annex B, meeting the requirements of GDPR Article 32.

### 6.4 Sub-Processors
AgentCloud will only engage Sub-Processors in accordance with Section 9 and will enter into written agreements with Sub-Processors imposing equivalent data protection obligations.

### 6.5 Assistance with Data Subject Rights
AgentCloud will assist Customer in responding to data subject requests within a commercially reasonable timeframe (no more than 5 business days after Customer request), including:
- Providing access to or copies of Customer's data held by AgentCloud
- Deleting data as directed
- Restricting or correcting data as directed
- Providing data in a portable format

### 6.6 Assistance with Compliance Obligations
AgentCloud will assist Customer with GDPR Articles 32-36 obligations including security, breach notification, data protection impact assessments (DPIAs), and prior consultations with supervisory authorities.

### 6.7 Audit Rights
AgentCloud will provide Customer (or Customer's authorized auditor) with all information reasonably necessary to demonstrate compliance with this DPA. Customer may conduct up to one audit per calendar year upon 30 days' written notice. Costs of audits exceeding one per year are borne by Customer.

---

## 7. Customer's Obligations

7.1 Customer ensures it has a lawful basis for all personal data it submits to the Services.

7.2 Customer is responsible for the accuracy, quality, and legality of personal data provided to AgentCloud.

7.3 Customer will not submit special category data without complying with Section 4.3.

7.4 Customer will comply with Applicable Data Protection Law as Controller, including providing required notices to data subjects.

7.5 Customer will ensure that AgentCloud's processing under this DPA (including Sub-Processor use as disclosed) is authorized under Customer's privacy notices and applicable law.

---

## 8. Security Incident Notification

8.1 AgentCloud will notify Customer without undue delay — and in no event more than **48 hours** after becoming aware of a Security Incident affecting Customer's personal data.

8.2 Notification will be delivered to Customer's designated security contact by email and will include:
- Description of the nature of the Security Incident
- Categories and approximate volume of data subjects affected
- Categories and approximate volume of personal data records affected
- Name and contact details of AgentCloud's data protection contact
- Likely consequences of the Security Incident
- Measures taken or proposed to address the incident

8.3 AgentCloud will cooperate with Customer's investigation and provide updates as information becomes available.

8.4 Customer is responsible for notifying supervisory authorities and affected data subjects as required by Applicable Data Protection Law.

8.5 Notification by AgentCloud does not constitute acknowledgment of fault or liability.

---

## 9. Sub-Processors

### 9.1 Authorization
Customer provides general authorization for AgentCloud to engage Sub-Processors, subject to the requirements of this Section.

### 9.2 Current Sub-Processors
The list of current Sub-Processors is maintained at agentcloud.ai/sub-processors and incorporated here by reference. The current list includes:

| Sub-Processor | Processing Activity | Location |
|---------------|--------------------|----|
| Hetzner Cloud | EU infrastructure hosting | Germany |
| [US Cloud Provider] | US infrastructure hosting | United States |
| Stripe | Payment processing | United States |
| HashiCorp Vault (or Railway) | Secrets management | [Location] |

### 9.3 Changes to Sub-Processors
AgentCloud will notify Customer at least **30 days in advance** of adding or replacing a Sub-Processor by email to Customer's designated contact and via the sub-processor change log at agentcloud.ai/sub-processors.

### 9.4 Customer Objection
Customer may object to a new Sub-Processor within 15 days of notice by providing written objection with legitimate grounds. AgentCloud will work to address the objection. If the parties cannot agree, Customer may terminate the affected Services on 30 days' notice without penalty for that portion only.

### 9.5 Sub-Processor Contracts
AgentCloud will impose on each Sub-Processor data protection obligations equivalent to those in this DPA. AgentCloud remains liable for Sub-Processor compliance.

### 9.6 AI Model Providers (Cloud Tier)
Where Customer uses the OpenClaw cloud tier, Customer acknowledges that AI inference requests are sent to third-party AI providers (Anthropic, OpenAI, Google). Customer may elect to use the NemoClaw local tier to avoid this. AgentCloud will maintain current AI provider contracts and DPAs and make them available to Customer upon request.

---

## 10. International Data Transfers

10.1 AgentCloud will not transfer Customer's personal data outside the EEA except where:
- Customer has selected a non-EU region (Customer consent via configuration)
- Standard Contractual Clauses (SCCs) are in place (included as Annex C)
- An adequacy decision exists for the destination country
- Another GDPR Chapter V transfer mechanism applies

10.2 For EU Customer data, AgentCloud defaults to EU-only infrastructure (Hetzner Frankfurt) with no international transfer.

10.3 Where SCCs apply, the relevant Module (Controller-to-Processor or Processor-to-Processor) is incorporated herein as Annex C.

---

## 11. Return and Deletion of Data

11.1 Upon expiration or termination of the Agreement (or upon Customer's earlier request), AgentCloud will, at Customer's choice:
- **Return** all Customer personal data in JSON or CSV format within 30 days, OR
- **Delete** all Customer personal data within 30 days and certify deletion in writing

11.2 Following the 90-day post-termination period in the Privacy Policy, AgentCloud will delete all remaining Customer data including backups, logs, and memory indexes.

11.3 AgentCloud may retain Customer personal data beyond the foregoing timelines only where required by Applicable Data Protection Law, and will inform Customer of such retention and its legal basis.

---

## 12. Records of Processing Activities

AgentCloud maintains internal records of processing activities (GDPR Article 30) and will make them available to Customer or supervisory authorities upon request.

---

## 13. Data Protection Officer / Contact

**AgentCloud Data Protection Contact:**  
[NAME OR TITLE]  
privacy@agentcloud.ai  
[Address]

**EU Representative (if applicable):**  
[NAME/ENTITY]  
[EU ADDRESS]

---

## 14. Liability and Indemnification

14.1 Each party is liable for the damage it causes by its breach of this DPA or Applicable Data Protection Law.

14.2 AgentCloud's liability under this DPA is limited as set forth in the Agreement's limitation of liability clause, except where such limitation is prohibited by Applicable Data Protection Law.

14.3 If AgentCloud is held liable for damages attributable to Customer's breach of its Controller obligations, AgentCloud may seek indemnification from Customer to the extent of Customer's responsibility.

---

## 15. Term, Termination, and Survival

15.1 This DPA is effective on the date above and continues until termination of the Agreement.

15.2 Sections 8, 11, 13, and 14 survive termination.

15.3 In case of conflict between this DPA and the Agreement, this DPA governs with respect to personal data processing.

---

## 16. Governing Law and Jurisdiction

This DPA is governed by the laws of [JURISDICTION], consistent with the Agreement. In the event of conflict with GDPR requirements, GDPR requirements prevail.

---

## Signatures

**Controller (Customer)**

Signed by: ___________________________  
Name: ___________________________  
Title: ___________________________  
Date: ___________________________  
Company: ___________________________  

**Processor (AgentCloud)**

Signed by: ___________________________  
Name: ___________________________  
Title: ___________________________  
Date: ___________________________  

---

## Annex A — Processing Details

*Summary for supervisory authority reference*

| Element | Detail |
|---------|--------|
| Subject matter | AI agent deployment and memory services |
| Duration | Term of Agreement |
| Nature | Automated AI processing, vector storage, retrieval |
| Purpose | Agent operation per Customer configuration |
| Data subject categories | Customer employees, end-users, third parties (as determined by Customer) |
| Personal data categories | Identity, contact, professional, communication, business data |

---

## Annex B — Technical and Organizational Security Measures

**Encryption:**
- All data encrypted in transit (TLS 1.3 minimum)
- All data encrypted at rest (AES-256)
- Memory databases encrypted at rest with per-tenant keys

**Access Control:**
- Principle of least privilege for all AgentCloud personnel
- MFA required for all access to production systems
- No AgentCloud employee has access to Customer agent conversation content
- Access logs maintained and reviewed regularly

**Tenant Isolation:**
- Each tenant deployed in isolated Docker namespace
- Separate memory volumes per tenant (no shared filesystem)
- Per-tenant secrets vault — no cross-tenant secret access
- Network isolation: tenant-to-tenant traffic blocked at infrastructure level

**Availability and Resilience:**
- Nightly encrypted backups with 30-day retention
- Multi-zone deployment for Enterprise customers
- Recovery time objective (RTO): 4 hours; Recovery point objective (RPO): 24 hours (Enterprise: 1 hour / 1 hour)

**Testing:**
- Annual third-party penetration testing
- Quarterly internal security reviews
- Automated vulnerability scanning on all container images
- Dependency security scanning in CI/CD pipeline

**Incident Response:**
- Written incident response plan, reviewed annually
- 24/7 security monitoring
- 48-hour breach notification commitment
- Post-incident reports available to Enterprise customers

**Physical Security:**
- Data centers hold ISO 27001 or equivalent certifications
- Physical access controlled and logged
- EU data in Hetzner Frankfurt (ISO 27001 certified)

---

## Annex C — Standard Contractual Clauses

*[For international transfers where required, attach the current EU Commission Standard Contractual Clauses (Commission Implementing Decision 2021/914) as applicable. Module 2 (Controller to Processor) typically applies for AgentCloud engagements. Available at: https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32021D0914]*

---

*This template was prepared for AgentCloud and should be reviewed by qualified legal counsel before execution. This is a starting point — specific customer situations may require modifications.*
