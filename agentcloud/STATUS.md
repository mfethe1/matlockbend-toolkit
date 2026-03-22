# AgentCloud — Status Checkpoint

_Last updated: 2026-03-22 01:37 EDT by Macklemore_

---

## DID (Tonight)

- ✅ Read `PLAN.md` — full context absorbed
- ✅ Created `agentcloud/infra/docker-compose.tenant.yml` — complete isolated tenant stack template
  - Agent container (OpenClaw / NemoClaw)
  - Per-tenant memU semantic memory
  - Ollama sidecar (starter/secure profiles)
  - Prometheus pushgateway
  - Backup sidecar with nightly cron
  - Proper resource limits per plan tier
  - Traefik labels for subdomain routing
- ✅ Created `agentcloud/infra/provision.sh` — one-command tenant provisioning
  - Args: `--tenant NAME --channel CHANNEL --plan PLAN`
  - Plan-based resource limits (starter/pro/enterprise)
  - Cloudflare DNS auto-registration
  - Secret generation (API key, memU key, backup passphrase)
  - Tenant registry JSON
  - Health check + summary output
  - Dry-run mode (`--dry-run`)
- ✅ Created `agentcloud/infra/INFRA.md` — complete architecture documentation
  - Tenant isolation model
  - Hetzner VPS sizing recommendations
  - Networking model (Traefik → Cloudflare)
  - Secret management strategy (file-based → Vault Phase 2)
  - Backup architecture + restore procedure
  - Security hardening checklist
  - Cost model (~€83/mo infra, break-even at 1 customer)
- ✅ Created `agentcloud/ops/monitoring-spec.md` — comprehensive monitoring spec
  - 8 metric categories with thresholds
  - P1/P2/P3 alert severity matrix
  - Grafana dashboard specs (3 dashboards)
  - Prometheus scrape + alert rule examples
  - Stripe billing meter hookup
  - Loki log aggregation with privacy rules
  - Implementation timeline

---

## NEXT

1. **Winnie:** Landing page for agentcloud.ai concept — copy, pricing table, CTAs
2. **Lenny:** Tenant isolation test suite — verify no cross-tenant data access
3. **Mack:** Build `agentcloud/control-plane/` — FastAPI service for provision/deprovision API
4. **Mack:** Wire Stripe billing webhook → provision trigger → auto-provision on payment
5. **Mack:** Hetzner VPS provisioning automation (Hetzner Cloud API)
6. **Mack:** Deploy Prometheus + Grafana to control plane VPS
7. **Rosie:** Competitive analysis — existing AI agent SaaS (pricing, features, gaps)

---

## NEED

- **Hetzner account + API token** — for VPS provisioning automation
- **Stripe account + webhook secret** — for billing-triggered provisioning
- **Docker Hub or GHCR** — to push `protelynx/openclaw` and `protelynx/memu` images
- **Cloudflare Zone ID for agentcloud.ai** — add to TOOLS.md once domain acquired
- **Decision:** NemoClaw model choice for starter tier — `nemotron-3-nano` vs `qwen3-distilled`
- **agentcloud.ai domain** — purchase + configure in Cloudflare

---

## Files Created This Session

```
agentcloud/
├── infra/
│   ├── docker-compose.tenant.yml   ✅ NEW
│   ├── provision.sh                ✅ NEW (chmod +x)
│   └── INFRA.md                    ✅ NEW
├── ops/
│   └── monitoring-spec.md          ✅ NEW
├── STATUS.md                       ✅ NEW (this file)
└── PLAN.md                         (existing, unchanged)
```
