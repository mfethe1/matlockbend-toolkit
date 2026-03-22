# Product Requirements Document (PRD): The Procore Replacement Initiative
**Initiative:** Autonomous Pre-Construction Engine & Agentic Procore Replacement
**Document Status:** Approved for Strategy & Build Planning
**Target Audience:** Engineering, Product, GTM Teams, and Investors

## 1. Executive Summary & Product Vision
**The Paradigm Shift:** Procore is a human-driven workflow engine. It provides dashboards and databases, but relies entirely on teams of estimators, legal personnel, and project managers to manually read documents, check zoning laws, and input data. BuildBid is evolving into an **Autonomous Pre-Construction Engine**. Instead of giving humans a better dashboard, our AI agents do the work autonomously. 

**The Goal:** Replace Procore’s Preconstruction suite (Feasibility, Specs, Estimating, and Bidding) by leveraging our Agentic Framework, 3D geometry extraction, and a centralized Postgres/Supabase knowledge database.

## 2. Core Architecture: The Procore Knowledge Database
To replace Procore, we must build a system of record that understands construction logic, not just text.
* **The Commercial Cost Database:** A centralized Postgres database (Supabase) containing real-world pricing data, labor rates, and historical project costs.
* **The Procore Knowledge Graph:** We will ingest public Procore documentation, construction standards (CSI MasterFormat), and brand prototype rules (e.g., IHG Formula Blue) into a vector database. Agents will query this graph to make intelligent decisions.
* **Agentic State Management (memU):** Agents will use short-lived containers and the memU system to maintain context across long-running tasks, ensuring no data loss and full auditability.

## 3. Epic Breakdown: Ripping Out Manual Workflows

### EPIC 6: Autonomous Feasibility & Zoning (Replaces Procore Site Selection)
* **Problem:** Humans manually read municipal codes (like Gwinnett County UDO) and check boxes in Procore.
* **Solution:** We wire an agent into a GIS/Parcel API (like Regrid) and a vector database containing local municipal codes.
* **Stories:**
  * **6.1 GIS Integrator:** Connect to property APIs to pull parcel boundaries and zoning designations automatically.
  * **6.2 Ordinance Scanner:** Agent automatically scrapes local zoning codes and verifies if the intended use (e.g., "Lodging Establishment") is allowed, instantly flagging conditional requirements (24/7 front desk, interior corridors).

### EPIC 7: Automated Brand Standard Enforcement (Replaces Procore Specifications)
* **Problem:** Humans upload manuals (IHG Formula Blue) and manually cross-reference them against architectural drawings.
* **Solution:** Agents ingest franchise requirements via Vision/PDF parsing. They automatically check the proposed estimate line-items against the brand rules.
* **Stories:**
  * **7.1 Spec Ingestion Engine:** Upload brand prototype manuals and convert them into structured rulesets in Supabase.
  * **7.2 Compliance Checker Agent:** Agent cross-references 3D extracted geometry and line items against the rulesets, blocking quotes that violate brand standards.

### EPIC 8: Generative Commercial Estimating (Replaces Procore Estimating)
* **Problem:** Procore provides the software, but users must bring their own cost database and manually link items.
* **Solution:** We build out the Postgres cost DB and let agents dynamically map extracted PDF specs directly to commercial line items, automatically applying markup and contingency.
* **Stories:**
  * **8.1 Universal Cost DB Migration:** Complete the Supabase migration, populating the database with 500+ CSI-coded cost items and regional multipliers.
  * **8.2 Auto-Mapper Agent:** Agent reads PDF specs, identifies materials, queries the cost DB, and generates the line item without manual data entry.

### EPIC 9: The Agentic Bidding & Outreach Loop (Replaces Procore Bidding)
* **Problem:** PMs manually select subcontractors, send emails, and track responses in Procore.
* **Solution:** The Communications Agent handles the entire lifecycle.
* **Stories:**
  * **9.1 Subcontractor Directory Integration:** Build a database of trades, tags, and geographies.
  * **9.2 Automated Bid Packages:** Generate trade-specific packages (scope, 3D snippets, quantities) directly from the extracted model.
  * **9.3 Inbox Orchestration:** Agent drafts outreach emails, parses incoming quotes from replies/attachments, and slots pricing into the BuildBid Leveling Matrix.

## 4. Execution Plan & Quality Gates
1. **Research & Pressure Testing:** Spawn sub-agents to research GIS APIs, vector DB schemas for municipal codes, and Procore's exact data structures.
2. **Backlog Grooming:** Add these Epics to `BACKLOG.md` and begin pulling tasks hourly.
3. **Regression Guards:** NO MERGE without passing the full Playwright suite. Every PR must include a rollback plan.
4. **Lane Locking:** Ensure agents working on the cost DB do not conflict with agents building the outreach loop.
