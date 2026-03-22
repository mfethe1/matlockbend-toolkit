# AgentCloud Monitoring Stack — Specification

_Owner: Macklemore (Infra/COO) | Last updated: 2026-03-22_

---

## Architecture Overview

```
Per-Tenant Pushgateway ──┐
                          ▼
                    Prometheus (scrapes all pushgateways)
                          │
                    ┌─────┴─────┐
                    ▼           ▼
                 Grafana    AlertManager
                  (UI)       │
                             ├─ PagerDuty (ops team)
                             └─ Telegram (customer-facing alerts)
                          
Logs (Loki) ──────────────────────── Grafana (unified view)
```

All metrics are **namespaced by tenant label**. Prometheus never scrapes content — only counters, gauges, histograms.

---

## Metric Namespaces

All metrics use the prefix `agentcloud_` and carry these mandatory labels:
- `tenant` — tenant slug (e.g., `acme-corp`)
- `plan` — `starter | pro | enterprise`
- `channel` — `telegram | discord | slack | teams`
- `env` — `production | staging`

---

## Per-Tenant Metrics

### 1. Agent Health

| Metric | Type | Description | Alert Threshold |
|--------|------|-------------|-----------------|
| `agentcloud_agent_up{tenant}` | Gauge | 1=healthy, 0=down | 0 for > 2 min → P1 |
| `agentcloud_agent_restart_total{tenant}` | Counter | Container restarts | > 3 in 1h → P2 |
| `agentcloud_agent_last_seen_seconds{tenant}` | Gauge | Unix timestamp of last activity | > 3600s → warn |
| `agentcloud_agent_memory_bytes{tenant}` | Gauge | RSS memory usage | > 90% limit → warn |
| `agentcloud_agent_cpu_percent{tenant}` | Gauge | CPU usage % | > 90% for 5m → warn |

### 2. Message Processing

| Metric | Type | Description | Alert Threshold |
|--------|------|-------------|-----------------|
| `agentcloud_messages_received_total{tenant,channel}` | Counter | Incoming messages | — |
| `agentcloud_messages_processed_total{tenant,status}` | Counter | Processed (success/error) | error rate > 5% → P2 |
| `agentcloud_message_latency_seconds{tenant}` | Histogram | End-to-end response time | p95 > 30s → warn |
| `agentcloud_message_queue_depth{tenant}` | Gauge | Pending messages | > 50 for 5m → warn |

### 3. Model Cost & Token Usage

| Metric | Type | Description | Alert Threshold |
|--------|------|-------------|-----------------|
| `agentcloud_tokens_input_total{tenant,model}` | Counter | Input tokens | — |
| `agentcloud_tokens_output_total{tenant,model}` | Counter | Output tokens | — |
| `agentcloud_model_cost_usd_total{tenant,model}` | Counter | Cumulative $ spend | > plan_budget/30 daily → P2 |
| `agentcloud_model_latency_seconds{tenant,model}` | Histogram | Model call latency | p95 > 60s → warn |
| `agentcloud_model_errors_total{tenant,model,error_type}` | Counter | Model API errors | > 10/hr → warn |

**Cost spike alert:** `agentcloud_model_cost_usd_total` increasing > 3x daily avg → P1 alert + auto-throttle.

### 4. Memory / memU Health

| Metric | Type | Description | Alert Threshold |
|--------|------|-------------|-----------------|
| `agentcloud_memu_up{tenant}` | Gauge | memU container health | 0 > 2min → P1 |
| `agentcloud_memu_memory_count{tenant}` | Gauge | Total memories stored | — |
| `agentcloud_memu_search_latency_seconds{tenant}` | Histogram | Search query latency | p95 > 5s → warn |
| `agentcloud_memu_index_size_bytes{tenant}` | Gauge | Vector index disk size | > plan_limit → warn |
| `agentcloud_memu_staleness_days{tenant}` | Gauge | Days since last memory write | > 7 → warn |

### 5. Channel Connectivity

| Metric | Type | Description | Alert Threshold |
|--------|------|-------------|-----------------|
| `agentcloud_channel_connected{tenant,channel}` | Gauge | Bot connected to channel | 0 > 5min → P1 |
| `agentcloud_channel_bot_token_valid{tenant}` | Gauge | Token validity (1=valid) | 0 → P1 |
| `agentcloud_channel_webhook_latency_seconds{tenant}` | Histogram | Webhook delivery time | p95 > 10s → warn |
| `agentcloud_channel_errors_total{tenant,error_type}` | Counter | Channel API errors | rate > 1/min → warn |

### 6. Cron Job Health

| Metric | Type | Description | Alert Threshold |
|--------|------|-------------|-----------------|
| `agentcloud_cron_last_run_seconds{tenant,job}` | Gauge | Last successful run timestamp | > expected_interval*2 → warn |
| `agentcloud_cron_run_total{tenant,job,status}` | Counter | Runs by status (success/fail) | fail rate > 20% → P2 |
| `agentcloud_cron_duration_seconds{tenant,job}` | Histogram | Job duration | > 3x avg → warn |

### 7. Backup Status

| Metric | Type | Description | Alert Threshold |
|--------|------|-------------|-----------------|
| `agentcloud_backup_last_success_seconds{tenant}` | Gauge | Last successful backup timestamp | > 86400s → P1 |
| `agentcloud_backup_size_bytes{tenant}` | Gauge | Backup archive size | — |
| `agentcloud_backup_duration_seconds{tenant}` | Histogram | Backup duration | — |
| `agentcloud_backup_errors_total{tenant}` | Counter | Backup failures | > 0 → P2 |

### 8. Billing Meters (Stripe Integration)

| Metric | Type | Description | Billing Hook |
|--------|------|-------------|--------------|
| `agentcloud_billing_messages_month{tenant}` | Gauge | Messages this billing cycle | → Stripe meter: `messages` |
| `agentcloud_billing_tokens_month{tenant}` | Gauge | Tokens this billing cycle | → Stripe meter: `tokens` |
| `agentcloud_billing_active_users{tenant}` | Gauge | Unique active users | → Stripe seat check |
| `agentcloud_billing_storage_gb{tenant}` | Gauge | Storage used (memory + memu) | → Stripe add-on trigger |

---

## Alert Thresholds & Severity

### P1 — Immediate (< 5 min response)
- Agent container down > 2 min
- memU down > 2 min
- Channel bot disconnected > 5 min
- Bot token invalid
- Last backup > 48 hours

**Routing:** PagerDuty (ops team) + Telegram to customer: "We're aware of an issue with your agent and are investigating."

### P2 — High (< 30 min response)
- Agent restart > 3x in 1 hour
- Message error rate > 5%
- Model cost spike > 3x daily avg
- Backup failure
- Cron failure rate > 20%

**Routing:** PagerDuty (ops team)

### P3 — Warning (< 2 hr response, batched)
- Message latency p95 > 30s
- Memory usage > 90% limit
- CPU > 90% for 5 min
- Queue depth > 50
- Search latency p95 > 5s

**Routing:** Telegram to ops team, batched digest every 2 hours

---

## Grafana Dashboard Specs

### Dashboard 1: AgentCloud Operations Hub (ops-only)

**Panels:**
1. Fleet overview — all tenants at a glance (status grid)
2. Active alerts by severity
3. Total message volume (all tenants, last 24h)
4. Total model spend (all tenants, last 24h, grouped by plan)
5. Memory usage distribution
6. Backup status heat map
7. Cron job health matrix

### Dashboard 2: Per-Tenant Detail (filterable by `tenant` label)

**Panels:**
1. Agent health + uptime history (30d)
2. Message volume + latency (7d)
3. Model usage by type + cost breakdown
4. memU: memory count, search latency, index size
5. Channel connectivity timeline
6. Cron job run history
7. Backup history + size trend
8. Billing meter: messages, tokens, users (current cycle)

### Dashboard 3: Cost & Billing Intelligence

**Panels:**
1. Per-tenant model cost by day (stacked bar)
2. Cost vs. plan limit (gauge per tenant)
3. Top 10 model consumers
4. Token efficiency ratio (output/input)
5. Projected month-end cost vs. revenue
6. Anomaly flags (> 2σ from 7-day avg)

---

## Prometheus Configuration Snippets

### Scrape config for tenant pushgateways
```yaml
# prometheus.yml
scrape_configs:
  - job_name: 'agentcloud_tenants'
    static_configs:
      - targets:
          - 'tenant_acme-corp_pushgateway:9091'
          - 'tenant_beta_pushgateway:9091'
    # Auto-discover via Docker labels (preferred):
    # docker_sd_configs:
    #   - host: unix:///var/run/docker.sock
    relabel_configs:
      - source_labels: [__address__]
        regex: 'tenant_(.+)_pushgateway:\d+'
        target_label: tenant
        replacement: '$1'
```

### Alert Rules
```yaml
# agentcloud-alerts.yml
groups:
  - name: agentcloud.p1
    rules:
      - alert: AgentDown
        expr: agentcloud_agent_up == 0
        for: 2m
        labels:
          severity: p1
        annotations:
          summary: "Agent down for tenant {{ $labels.tenant }}"
          runbook: "https://docs.agentcloud.ai/runbooks/agent-down"

      - alert: ChannelDisconnected
        expr: agentcloud_channel_connected == 0
        for: 5m
        labels:
          severity: p1
        annotations:
          summary: "Channel disconnected: {{ $labels.tenant }} / {{ $labels.channel }}"

      - alert: BackupStale
        expr: (time() - agentcloud_backup_last_success_seconds) > 172800
        labels:
          severity: p1
        annotations:
          summary: "Backup > 48h old for {{ $labels.tenant }}"

  - name: agentcloud.p2
    rules:
      - alert: CostSpike
        expr: |
          increase(agentcloud_model_cost_usd_total[1h]) > 
          (avg_over_time(agentcloud_model_cost_usd_total[7d]) * 3)
        labels:
          severity: p2
        annotations:
          summary: "Cost spike for {{ $labels.tenant }}: {{ $value | humanizePercentage }} above avg"

      - alert: MessageErrorRate
        expr: |
          rate(agentcloud_messages_processed_total{status="error"}[5m]) /
          rate(agentcloud_messages_processed_total[5m]) > 0.05
        labels:
          severity: p2
        annotations:
          summary: "Message error rate > 5% for {{ $labels.tenant }}"
```

---

## Stripe Billing Meter Hookup

### Meter Events (pushed hourly)

```python
# billing_sync.py — runs every hour as cron
import stripe
from prometheus_client import CollectorRegistry

def sync_billing_meters():
    for tenant in get_active_tenants():
        metrics = query_prometheus(f'agentcloud_billing_messages_month{{tenant="{tenant}"}}')
        stripe.billing.MeterEvent.create(
            event_name="agentcloud_messages",
            payload={
                "value": str(int(metrics["messages"])),
                "stripe_customer_id": tenant["stripe_customer_id"],
            },
            timestamp=int(time.time()),
        )
```

### Add-On Triggers

| Condition | Stripe Action |
|-----------|--------------|
| `active_users > plan_max_users` | Flag for upgrade prompt |
| `storage_gb > plan_storage_limit` | Add storage add-on line item |
| `tokens_month > plan_token_limit` | Throttle + upgrade prompt |

---

## Loki Log Aggregation

### Log Labels (no content, only metadata)
```
{tenant="acme-corp", service="agent", level="error", skill="github"}
```

### Retention Policy
- Starter: 7 days
- Pro: 30 days
- Enterprise: 90 days

### Log Exclusions (privacy protection)
- Never log message content (`message.text`, `message.caption`)
- Never log file contents processed by agent
- Log only: timestamp, tenant, skill_name, action_type, status, latency_ms, error_type

---

## Implementation Timeline

| Week | Deliverable |
|------|-------------|
| 1 | Prometheus + Grafana deployed on control plane VPS |
| 1 | Agent emits health + message metrics via pushgateway |
| 2 | P1 alerts wired to PagerDuty + Telegram |
| 2 | Grafana: Ops Hub dashboard live |
| 3 | Per-tenant detail dashboard |
| 3 | Loki log aggregation |
| 4 | Stripe billing meter sync |
| 4 | Cost spike anomaly detection |
| 6 | Per-tenant dashboard shareable with customer (read-only, filtered) |
