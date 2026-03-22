# AgentCloud Infrastructure Architecture

_Owner: Macklemore (Infra/COO) | Last updated: 2026-03-22_

---

## Overview

AgentCloud provisions **fully isolated, single-tenant OpenClaw agent instances** for each customer. No shared runtime, no cross-tenant data. Each tenant is a self-contained Docker Compose stack running on Hetzner VPS infrastructure.

```
Customer                     AgentCloud Infrastructure
──────                       ────────────────────────────────────────────────
Team on Telegram  ←→  Bot  ←→  [Hetzner VPS]
                                  ├── tenant_acme_agent (OpenClaw)
                                  ├── tenant_acme_memu  (memU semantic memory)
                                  ├── tenant_acme_ollama (NemoClaw, starter)
                                  └── tenant_acme_backup (nightly snapshot)

Team on Discord   ←→  Bot  ←→  [Hetzner VPS]
                                  ├── tenant_beta_agent
                                  └── ...
```

---

## Tenant Isolation Model

### Per-Tenant Resources

| Resource         | Isolation Method                            |
|------------------|---------------------------------------------|
| Docker network   | Dedicated bridge network per tenant         |
| Volumes          | Named volumes prefixed with tenant slug     |
| Memory / memU    | Separate container, separate storage path   |
| Secrets          | `.env` file, `chmod 600`, never in images   |
| Model keys       | Injected via env, never logged              |
| Bot token        | Per-tenant, per-channel, rotatable          |
| Monitoring       | Pushgateway with tenant label, no data mix  |
| DNS              | `{tenant}.agentcloud.ai` via Cloudflare     |

### What's Shared (Control Plane Only)
- Traefik reverse proxy (routes by subdomain, no data access)
- Prometheus + Grafana (metrics only — no message content)
- Cloudflare DNS zone
- Host OS and Docker daemon

---

## Hetzner VPS Sizing Recommendations

### Starter Plan Tenants (NemoClaw / local inference)

| VPS Type      | CPU  | RAM   | Storage | Price/mo | Tenants |
|---------------|------|-------|---------|----------|---------|
| CX31          | 2    | 8 GB  | 80 GB   | ~€11     | 1-2     |
| CX41          | 4    | 16 GB | 160 GB  | ~€18     | 3-4     |
| CX52          | 8    | 32 GB | 240 GB  | ~€36     | 6-8     |

> NemoClaw (nemotron-3-nano 30B) needs ~5 GB VRAM or RAM for inference. Starter tenants share the host's Ollama or get their own container.

### Pro / Enterprise Tenants (cloud model routing, no local inference)

| VPS Type      | CPU  | RAM   | Storage | Price/mo | Tenants |
|---------------|------|-------|---------|----------|---------|
| CX21          | 2    | 4 GB  | 40 GB   | ~€6      | 3-5     |
| CX31          | 2    | 8 GB  | 80 GB   | ~€11     | 6-10    |
| CX41          | 4    | 16 GB | 160 GB  | ~€18     | 10-20   |

> Pro/Enterprise use cloud model routing (Anthropic, OpenAI, Gemini) so inference is not on-host. Agent + memU use ~400-800 MB RAM per tenant.

### Recommended Topology

```
Phase 1 (0-20 tenants):
  2x CX41 (HA pair, Hetzner EU) + 1x CX21 (control plane)

Phase 2 (20-100 tenants):
  4x CX52 (tenant workers, EU) + 1x CX41 (control plane + Traefik)
  Consider: Hetzner Load Balancer (LB11, ~€6/mo)

Phase 3 (100+ tenants):
  K8s cluster (Hetzner Cloud K8s or self-managed)
  Separate cluster per region (EU, US, APAC)
```

### Storage Strategy
- **Primary:** Hetzner Volume (attached block storage, replicated)
- **Daily backup:** Hetzner snapshot OR rclone → Cloudflare R2 (encrypted)
- **Database:** Postgres on Railway for control plane (billing, registry)

---

## Networking Model

### Inbound Traffic Flow

```
Internet
  │
  ▼
Cloudflare (DDoS, WAF, SSL termination)
  │  {tenant}.agentcloud.ai → A record → VPS IP
  ▼
Traefik (reverse proxy, port 443)
  │  routes by Host header to correct agent container
  ▼
tenant_{name}_agent:8080 (OpenClaw HTTP health/webhook endpoint)
```

### Internal Network (per tenant)
- Each tenant gets `tenant_{name}_net` — a Docker bridge network
- Containers on this network can talk to each other by service name
- No cross-tenant container communication possible by design
- Pushgateway exposed internally only (never public)

### Port Allocation
- Agent webhook: assigned by Traefik (no fixed ports)
- memU API: internal only (`:8000`)
- Ollama: internal only (`:11434`)
- Pushgateway: internal only (`:9091`)

---

## Secret Management Strategy

### Current (Phase 1): File-Based Secrets

Each tenant gets a `.env` file at:
```
/opt/agentcloud/tenants/{tenant_name}/.env
```

Properties:
- `chmod 600` — readable only by root / deploy user
- Never committed to git
- Never included in Docker images
- Rotatable: stop, update `.env`, start

### Phase 2: HashiCorp Vault (planned)

```
vault kv put secret/agentcloud/tenants/{name} \
  bot_token=... \
  memu_key=... \
  anthropic_key=...
```

Vault agent sidecar injects secrets as env vars at container startup.

### Secret Rotation Protocol

1. Generate new secret
2. Update in vault or `.env`
3. `docker restart tenant_{name}_agent`
4. Verify health check passes
5. Revoke old secret at source (Telegram BotFather, Discord Developer Portal, etc.)

### What We Never Store
- Customer message content
- Customer file contents
- End-user PII
- Plaintext secrets in code or logs

---

## Backup Architecture

### Nightly Backup Schedule (2 AM UTC)

```bash
# Per-tenant backup sidecar runs:
1. tar + encrypt volumes (AES-256, tenant-specific passphrase)
2. rclone copy → s3://agentcloud-backups/{tenant}/{date}/
3. Verify checksum
4. Prune backups older than 30 days
5. Push metric: agentcloud_backup_success{tenant="..."} 1
```

### Backup Contents
- `/backup/memory` — OpenClaw agent memory (config, skills, workspace)
- `/backup/memu` — Semantic memory index + vectors
- `/backup/config` — Tenant configuration files

### Recovery Procedure
```bash
# List backups for a tenant
aws s3 ls s3://agentcloud-backups/{tenant_name}/

# Restore
BACKUP_DATE="2026-03-21"
aws s3 cp s3://agentcloud-backups/{tenant}/${BACKUP_DATE}/ . --recursive
openssl enc -d -aes-256-cbc -k "${BACKUP_PASSPHRASE}" -in memory.tar.gz.enc | tar xz -C /opt/agentcloud/tenants/{tenant}/memory/

# Restart
docker compose -f /opt/agentcloud/tenants/{tenant}/docker-compose.yml up -d
```

### RPO / RTO Targets
- **RPO:** < 24 hours (nightly backups)
- **RTO:** < 2 hours (manual restore)
- Enterprise SLA: < 4 hour RTO committed

---

## Provision Workflow

```
1. Customer signs up + pays (Stripe)
         │
         ▼
2. Provision script triggered:
   ./provision.sh --tenant acme-corp --channel telegram --plan starter
         │
         ├── Creates /opt/agentcloud/tenants/acme-corp/.env
         ├── Symlinks docker-compose.tenant.yml
         ├── Registers DNS (Cloudflare API)
         ├── Pulls Docker images
         ├── docker compose up -d
         └── Health checks pass
         │
         ▼
3. Register in control plane DB (tenant registry)
         │
         ▼
4. Email customer: "Your agent is ready at acme-corp.agentcloud.ai"
         │
         ▼
5. Monitoring starts (Prometheus scrapes pushgateway, Grafana dashboard auto-created)
```

---

## Deprovision Workflow

```bash
# Graceful shutdown
docker compose -f /opt/agentcloud/tenants/{tenant}/docker-compose.yml down

# Backup final state
/opt/agentcloud/scripts/backup-tenant.sh {tenant} final

# Remove containers + volumes (DESTRUCTIVE — requires confirmation)
docker compose -f /opt/agentcloud/tenants/{tenant}/docker-compose.yml down -v
rm -rf /opt/agentcloud/tenants/{tenant}

# Remove DNS record (via Cloudflare API)
# Update billing (Stripe cancellation already handled upstream)
```

---

## Control Plane

### Tenant Registry (`/opt/agentcloud/tenants/registry.json`)
```json
{
  "tenants": {
    "acme-corp": {
      "channel": "telegram",
      "plan": "starter",
      "created": "2026-03-22T01:00:00Z",
      "status": "active"
    }
  }
}
```

### Planned Control Plane API (Phase 2)
- `POST /api/v1/tenants` — provision
- `DELETE /api/v1/tenants/{name}` — deprovision
- `GET /api/v1/tenants/{name}/status` — health
- `PUT /api/v1/tenants/{name}/plan` — upgrade/downgrade
- Auth: internal API key, never exposed publicly

---

## Security Hardening Checklist

- [x] Per-tenant Docker network isolation
- [x] Secrets in `chmod 600` `.env` files, not images
- [x] No cross-tenant volume mounts
- [x] Traefik handles TLS (Let's Encrypt), no tenant sees others' traffic
- [x] Cloudflare WAF in front of all ingress
- [ ] Vault secret management (Phase 2)
- [ ] CrowdSec for automated threat response
- [ ] Fail2ban on SSH
- [ ] UFW: only ports 80, 443, 22 public
- [ ] Automated security patches via unattended-upgrades
- [ ] SOC 2 Type II (Month 6 target)

---

## Cost Model (Hetzner EU)

| Component                  | Monthly Cost |
|----------------------------|-------------|
| 2x CX41 tenant workers     | €36         |
| 1x CX21 control plane      | €6          |
| Hetzner LB11               | €6          |
| Hetzner Volumes (2TB)      | ~€20        |
| Cloudflare R2 backup (1TB) | ~€15        |
| **Total infra**            | **~€83/mo** |

Break-even at 1 Starter customer ($149/mo) at minimal scale.
Profitable at 2+ customers on any tier.
