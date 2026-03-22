#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# AgentCloud — Tenant Provisioning Script
# Usage: ./provision.sh --tenant TENANT_NAME --channel CHANNEL --plan PLAN
#
# Required args:
#   --tenant    Tenant slug (lowercase, hyphens OK: e.g. "acme-corp")
#   --channel   telegram | discord | slack | teams
#   --plan      starter | pro | enterprise
#
# Required env vars (or loaded from secrets file):
#   BOT_TOKEN           — channel bot token
#   BACKUP_PASSPHRASE   — encryption passphrase for backups
#
# Optional env vars:
#   ANTHROPIC_API_KEY, OPENAI_API_KEY, GOOGLE_API_KEY
#   OPENCLAW_VERSION (default: latest)
#   TENANT_ROOT (default: /opt/agentcloud/tenants)
#   DRY_RUN=1 to preview without executing
# ─────────────────────────────────────────────────────────────────────────────
set -euo pipefail

# ── Defaults ─────────────────────────────────────────────────────────────────
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TENANT_ROOT="${TENANT_ROOT:-/opt/agentcloud/tenants}"
OPENCLAW_VERSION="${OPENCLAW_VERSION:-latest}"
DRY_RUN="${DRY_RUN:-0}"
LOG_FILE="/var/log/agentcloud/provision.log"

# ── Color output ─────────────────────────────────────────────────────────────
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; BLUE='\033[0;34m'; NC='\033[0m'
info()    { echo -e "${BLUE}[INFO]${NC}  $*" | tee -a "${LOG_FILE}" 2>/dev/null || echo -e "${BLUE}[INFO]${NC}  $*"; }
success() { echo -e "${GREEN}[OK]${NC}    $*" | tee -a "${LOG_FILE}" 2>/dev/null || echo -e "${GREEN}[OK]${NC}    $*"; }
warn()    { echo -e "${YELLOW}[WARN]${NC}  $*" | tee -a "${LOG_FILE}" 2>/dev/null || echo -e "${YELLOW}[WARN]${NC}  $*"; }
error()   { echo -e "${RED}[ERROR]${NC} $*" | tee -a "${LOG_FILE}" 2>/dev/null || echo -e "${RED}[ERROR]${NC} $*"; exit 1; }
run()     { if [[ "${DRY_RUN}" == "1" ]]; then echo "[DRY-RUN] $*"; else eval "$*"; fi; }

# ── Parse args ───────────────────────────────────────────────────────────────
TENANT_NAME=""
TENANT_CHANNEL=""
TENANT_PLAN=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --tenant)  TENANT_NAME="$2"; shift 2 ;;
    --channel) TENANT_CHANNEL="$2"; shift 2 ;;
    --plan)    TENANT_PLAN="$2"; shift 2 ;;
    --dry-run) DRY_RUN=1; shift ;;
    --help|-h)
      echo "Usage: $0 --tenant NAME --channel CHANNEL --plan PLAN [--dry-run]"
      echo "Channels: telegram | discord | slack | teams"
      echo "Plans:    starter | pro | enterprise"
      exit 0
      ;;
    *) error "Unknown arg: $1" ;;
  esac
done

# ── Validate ─────────────────────────────────────────────────────────────────
[[ -z "${TENANT_NAME}" ]]    && error "--tenant is required"
[[ -z "${TENANT_CHANNEL}" ]] && error "--channel is required"
[[ -z "${TENANT_PLAN}" ]]    && error "--plan is required"

# Normalize tenant slug: lowercase, replace spaces with hyphens, strip bad chars
TENANT_NAME=$(echo "${TENANT_NAME}" | tr '[:upper:]' '[:lower:]' | tr ' ' '-' | tr -cd '[:alnum:]-')
[[ -z "${TENANT_NAME}" ]] && error "Tenant name is empty after normalization"
[[ ${#TENANT_NAME} -gt 40 ]] && error "Tenant name too long (max 40 chars)"

case "${TENANT_CHANNEL}" in
  telegram|discord|slack|teams) ;;
  *) error "Invalid channel: ${TENANT_CHANNEL}. Use: telegram | discord | slack | teams" ;;
esac

case "${TENANT_PLAN}" in
  starter|pro|enterprise) ;;
  *) error "Invalid plan: ${TENANT_PLAN}. Use: starter | pro | enterprise" ;;
esac

# ── Plan config ───────────────────────────────────────────────────────────────
case "${TENANT_PLAN}" in
  starter)
    PLAN_MEMORY_DAYS=14
    PLAN_MAX_USERS=5
    PLAN_MAX_AGENTS=1
    PLAN_CLOUD_MODELS="false"
    CPU_LIMIT="1.0"
    MEM_LIMIT="1G"
    OLLAMA_CPU_LIMIT="2.0"
    OLLAMA_MEM_LIMIT="4G"
    COMPOSE_PROFILES="starter"
    ;;
  pro)
    PLAN_MEMORY_DAYS=90
    PLAN_MAX_USERS=25
    PLAN_MAX_AGENTS=3
    PLAN_CLOUD_MODELS="true"
    CPU_LIMIT="2.0"
    MEM_LIMIT="2G"
    OLLAMA_CPU_LIMIT="0"
    OLLAMA_MEM_LIMIT="0"
    COMPOSE_PROFILES="pro"
    ;;
  enterprise)
    PLAN_MEMORY_DAYS=365
    PLAN_MAX_USERS=999
    PLAN_MAX_AGENTS=10
    PLAN_CLOUD_MODELS="true"
    CPU_LIMIT="4.0"
    MEM_LIMIT="4G"
    OLLAMA_CPU_LIMIT="4.0"
    OLLAMA_MEM_LIMIT="8G"
    COMPOSE_PROFILES="enterprise"
    ;;
esac

info "Provisioning tenant: ${TENANT_NAME} | channel: ${TENANT_CHANNEL} | plan: ${TENANT_PLAN}"

# ── Check for existing tenant ─────────────────────────────────────────────────
TENANT_DIR="${TENANT_ROOT}/${TENANT_NAME}"
if [[ -d "${TENANT_DIR}" ]]; then
  warn "Tenant directory already exists: ${TENANT_DIR}"
  read -r -p "Overwrite? This will recreate the env file (containers kept). [y/N] " confirm
  [[ "${confirm}" != "y" ]] && error "Aborted."
fi

# ── Secrets loading ───────────────────────────────────────────────────────────
SECRETS_FILE="${HOME}/.agentcloud/secrets"
if [[ -f "${SECRETS_FILE}" ]]; then
  # shellcheck disable=SC1090
  source "${SECRETS_FILE}"
  info "Loaded secrets from ${SECRETS_FILE}"
fi

BOT_TOKEN="${BOT_TOKEN:-${TENANT_BOT_TOKEN:-}}"
[[ -z "${BOT_TOKEN}" ]] && error "BOT_TOKEN env var is required (or set TENANT_BOT_TOKEN)"

BACKUP_PASSPHRASE="${BACKUP_PASSPHRASE:-}"
[[ -z "${BACKUP_PASSPHRASE}" ]] && {
  BACKUP_PASSPHRASE=$(openssl rand -hex 32)
  warn "BACKUP_PASSPHRASE not set — generated: ${BACKUP_PASSPHRASE}"
  warn "STORE THIS SAFELY — you'll need it to restore backups."
}

# Generate per-tenant API key and memU key
TENANT_API_KEY=$(openssl rand -hex 24)
MEMU_API_KEY=$(openssl rand -hex 24)

# ── Create tenant directory + env file ───────────────────────────────────────
run "mkdir -p '${TENANT_DIR}'"
run "mkdir -p /var/log/agentcloud"

ENV_FILE="${TENANT_DIR}/.env"
info "Writing env file: ${ENV_FILE}"

if [[ "${DRY_RUN}" != "1" ]]; then
  cat > "${ENV_FILE}" << EOF
# AgentCloud Tenant: ${TENANT_NAME}
# Generated: $(date -u +%Y-%m-%dT%H:%M:%SZ)
# Plan: ${TENANT_PLAN} | Channel: ${TENANT_CHANNEL}

TENANT_NAME=${TENANT_NAME}
TENANT_CHANNEL=${TENANT_CHANNEL}
TENANT_PLAN=${TENANT_PLAN}
TENANT_BOT_TOKEN=${BOT_TOKEN}
TENANT_API_KEY=${TENANT_API_KEY}
OPENCLAW_VERSION=${OPENCLAW_VERSION}

# Plan limits
PLAN_MEMORY_DAYS=${PLAN_MEMORY_DAYS}
PLAN_MAX_USERS=${PLAN_MAX_USERS}
PLAN_MAX_AGENTS=${PLAN_MAX_AGENTS}
PLAN_CLOUD_MODELS=${PLAN_CLOUD_MODELS}

# Resource limits
CPU_LIMIT=${CPU_LIMIT}
MEM_LIMIT=${MEM_LIMIT}
OLLAMA_CPU_LIMIT=${OLLAMA_CPU_LIMIT}
OLLAMA_MEM_LIMIT=${OLLAMA_MEM_LIMIT}

# Memory service
MEMU_API_KEY=${MEMU_API_KEY}
MEMU_VERSION=latest

# Cloud model keys (pro/enterprise only)
ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY:-}
OPENAI_API_KEY=${OPENAI_API_KEY:-}
GOOGLE_API_KEY=${GOOGLE_API_KEY:-}

# Backup
BACKUP_S3_BUCKET=${BACKUP_S3_BUCKET:-agentcloud-backups}
BACKUP_AWS_KEY=${BACKUP_AWS_KEY:-}
BACKUP_AWS_SECRET=${BACKUP_AWS_SECRET:-}
BACKUP_ENCRYPT_PASSPHRASE=${BACKUP_PASSPHRASE}
EOF
  chmod 600 "${ENV_FILE}"
fi

# ── Symlink the compose template ─────────────────────────────────────────────
COMPOSE_SRC="${SCRIPT_DIR}/docker-compose.tenant.yml"
COMPOSE_DEST="${TENANT_DIR}/docker-compose.yml"
run "ln -sf '${COMPOSE_SRC}' '${COMPOSE_DEST}'"

# ── Register with Cloudflare DNS (if token present) ──────────────────────────
CLOUDFLARE_TOKEN="${CLOUDFLARE_API_TOKEN:-}"
CLOUDFLARE_ZONE_ID="${AGENTCLOUD_ZONE_ID:-}"
if [[ -n "${CLOUDFLARE_TOKEN}" && -n "${CLOUDFLARE_ZONE_ID}" ]]; then
  info "Registering DNS: ${TENANT_NAME}.agentcloud.ai"
  VPS_IP=$(curl -s4 https://ifconfig.me || echo "")
  if [[ -n "${VPS_IP}" ]]; then
    run "curl -s -X POST 'https://api.cloudflare.com/client/v4/zones/${CLOUDFLARE_ZONE_ID}/dns_records' \
      -H 'Authorization: Bearer ${CLOUDFLARE_TOKEN}' \
      -H 'Content-Type: application/json' \
      --data '{\"type\":\"A\",\"name\":\"${TENANT_NAME}\",\"content\":\"${VPS_IP}\",\"ttl\":1,\"proxied\":true}'"
    success "DNS record created: ${TENANT_NAME}.agentcloud.ai → ${VPS_IP}"
  else
    warn "Could not determine VPS IP — DNS not registered"
  fi
else
  warn "CLOUDFLARE_API_TOKEN or AGENTCLOUD_ZONE_ID not set — skipping DNS registration"
fi

# ── Pull images ───────────────────────────────────────────────────────────────
info "Pulling Docker images..."
run "cd '${TENANT_DIR}' && COMPOSE_PROFILES=${COMPOSE_PROFILES} docker compose --env-file '${ENV_FILE}' pull"

# ── Start the stack ───────────────────────────────────────────────────────────
info "Starting tenant stack..."
run "cd '${TENANT_DIR}' && COMPOSE_PROFILES=${COMPOSE_PROFILES} docker compose --env-file '${ENV_FILE}' up -d"

# ── Health check ──────────────────────────────────────────────────────────────
if [[ "${DRY_RUN}" != "1" ]]; then
  info "Waiting for agent health check..."
  MAX_WAIT=60
  ELAPSED=0
  until curl -sf "http://localhost/health" -H "X-Tenant: ${TENANT_NAME}" &>/dev/null; do
    sleep 5
    ELAPSED=$((ELAPSED + 5))
    if [[ $ELAPSED -ge $MAX_WAIT ]]; then
      warn "Health check timed out after ${MAX_WAIT}s — check logs with: docker logs tenant_${TENANT_NAME}_agent"
      break
    fi
  done
fi

# ── Register in tenant registry ──────────────────────────────────────────────
REGISTRY_FILE="${TENANT_ROOT}/registry.json"
if [[ "${DRY_RUN}" != "1" ]]; then
  TIMESTAMP=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  if command -v jq &>/dev/null && [[ -f "${REGISTRY_FILE}" ]]; then
    jq --arg t "${TENANT_NAME}" \
       --arg c "${TENANT_CHANNEL}" \
       --arg p "${TENANT_PLAN}" \
       --arg ts "${TIMESTAMP}" \
       '.tenants[$t] = {channel: $c, plan: $p, created: $ts, status: "active"}' \
       "${REGISTRY_FILE}" > "${REGISTRY_FILE}.tmp" && mv "${REGISTRY_FILE}.tmp" "${REGISTRY_FILE}"
  else
    mkdir -p "$(dirname "${REGISTRY_FILE}")"
    echo "{\"tenants\":{\"${TENANT_NAME}\":{\"channel\":\"${TENANT_CHANNEL}\",\"plan\":\"${TENANT_PLAN}\",\"created\":\"${TIMESTAMP}\",\"status\":\"active\"}}}" > "${REGISTRY_FILE}"
  fi
fi

# ── Summary ───────────────────────────────────────────────────────────────────
echo ""
success "═══════════════════════════════════════════════════════"
success " Tenant provisioned: ${TENANT_NAME}"
success "═══════════════════════════════════════════════════════"
echo ""
echo "  Tenant:   ${TENANT_NAME}"
echo "  Channel:  ${TENANT_CHANNEL}"
echo "  Plan:     ${TENANT_PLAN}"
echo "  Dir:      ${TENANT_DIR}"
echo "  URL:      https://${TENANT_NAME}.agentcloud.ai"
echo ""
echo "  API Key:  ${TENANT_API_KEY}"
echo "  memU Key: ${MEMU_API_KEY}"
echo ""
echo "  Manage:"
echo "    docker logs tenant_${TENANT_NAME}_agent"
echo "    docker compose -f ${COMPOSE_DEST} --env-file ${ENV_FILE} ps"
echo "    docker compose -f ${COMPOSE_DEST} --env-file ${ENV_FILE} down"
echo ""

# Save summary to tenant dir
if [[ "${DRY_RUN}" != "1" ]]; then
  cat > "${TENANT_DIR}/PROVISION_SUMMARY.md" << EOF
# Tenant: ${TENANT_NAME}
Provisioned: $(date -u +%Y-%m-%dT%H:%M:%SZ)

| Field    | Value |
|----------|-------|
| Channel  | ${TENANT_CHANNEL} |
| Plan     | ${TENANT_PLAN} |
| URL      | https://${TENANT_NAME}.agentcloud.ai |
| API Key  | ${TENANT_API_KEY} |

## Quick commands
\`\`\`bash
# Status
docker compose -f ${COMPOSE_DEST} --env-file ${ENV_FILE} ps

# Logs
docker logs tenant_${TENANT_NAME}_agent -f

# Stop
docker compose -f ${COMPOSE_DEST} --env-file ${ENV_FILE} down

# Restart agent only
docker restart tenant_${TENANT_NAME}_agent
\`\`\`
EOF
fi

exit 0
