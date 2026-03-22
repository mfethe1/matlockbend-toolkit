#!/bin/bash

# JiraFlow Setup Wizard
# Interactive CLI for initial configuration
# Usage: ./scripts/setup-wizard.sh

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color
BOLD='\033[1m'

# Banner
print_banner() {
    echo -e "${CYAN}"
    echo "╔═══════════════════════════════════════════════════════════════╗"
    echo "║                                                               ║"
    echo "║     ██╗██╗██████╗  █████╗ ███████╗██╗      ██████╗ ██╗    ██╗ ║"
    echo "║     ██║██║██╔══██╗██╔══██╗██╔════╝██║     ██╔═══██╗██║    ██║ ║"
    echo "║     ██║██║██████╔╝███████║█████╗  ██║     ██║   ██║██║ █╗ ██║ ║"
    echo "║██   ██║██║██╔══██╗██╔══██║██╔══╝  ██║     ██║   ██║██║███╗██║ ║"
    echo "║╚█████╔╝██║██║  ██║██║  ██║██║     ███████╗╚██████╔╝╚███╔███╔╝ ║"
    echo "║ ╚════╝ ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝     ╚══════╝ ╚═════╝  ╚══╝╚══╝  ║"
    echo "║                                                               ║"
    echo "║                  AI-Powered Jira Automation                   ║"
    echo "║                                                               ║"
    echo "╚═══════════════════════════════════════════════════════════════╝"
    echo -e "${NC}"
}

# Helper functions
info() { echo -e "${BLUE}ℹ${NC} $1"; }
success() { echo -e "${GREEN}✓${NC} $1"; }
warning() { echo -e "${YELLOW}⚠${NC} $1"; }
error() { echo -e "${RED}✗${NC} $1"; }
prompt() { echo -e "${CYAN}?${NC} $1"; }

# Check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check prerequisites
check_prerequisites() {
    echo -e "\n${BOLD}Checking prerequisites...${NC}\n"
    
    local missing=()
    
    # Docker
    if command_exists docker; then
        success "Docker installed ($(docker --version | cut -d' ' -f3 | tr -d ','))"
    else
        missing+=("docker")
        error "Docker not found"
    fi
    
    # Docker Compose
    if command_exists docker-compose || docker compose version >/dev/null 2>&1; then
        success "Docker Compose available"
    else
        missing+=("docker-compose")
        error "Docker Compose not found"
    fi
    
    # Python (optional but recommended)
    if command_exists python3; then
        success "Python 3 installed ($(python3 --version | cut -d' ' -f2))"
    else
        warning "Python 3 not found (optional, required for local development)"
    fi
    
    # Git
    if command_exists git; then
        success "Git installed"
    else
        warning "Git not found (optional)"
    fi
    
    if [ ${#missing[@]} -gt 0 ]; then
        echo ""
        error "Missing required dependencies: ${missing[*]}"
        echo "Please install them and run this script again."
        exit 1
    fi
    
    success "All prerequisites met!"
}

# Prompt for input with default
prompt_input() {
    local prompt="$1"
    local default="$2"
    local value=""
    
    if [ -n "$default" ]; then
        read -p "$(echo -e "${CYAN}?${NC} $prompt [$default]: ")" value
        value="${value:-$default}"
    else
        read -p "$(echo -e "${CYAN}?${NC} $prompt: ")" value
    fi
    
    echo "$value"
}

# Prompt for yes/no
prompt_yes_no() {
    local prompt="$1"
    local default="${2:-y}"
    
    if [ "$default" = "y" ]; then
        read -p "$(echo -e "${CYAN}?${NC} $prompt [Y/n]: ")" response
        case "$response" in
            [nN][oO]|[nN]) return 1 ;;
            *) return 0 ;;
        esac
    else
        read -p "$(echo -e "${CYAN}?${NC} $prompt [y/N]: ")" response
        case "$response" in
            [yY][eE][sS]|[yY]) return 0 ;;
            *) return 1 ;;
        esac
    fi
}

# Prompt for secret input
prompt_secret() {
    local prompt="$1"
    local value=""
    
    read -s -p "$(echo -e "${CYAN}?${NC} $prompt: ")" value
    echo ""  # New line after hidden input
    echo "$value"
}

# Generate random string
# Prefers openssl, but falls back to python3 or /dev/urandom so the wizard works
# on minimal systems.
generate_secret() {
    if command_exists openssl; then
        openssl rand -base64 32 | tr -d '/+=' | head -c 32
        return 0
    fi

    if command_exists python3; then
        python3 - <<'PY'
import secrets
alphabet = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
print(''.join(secrets.choice(alphabet) for _ in range(32)))
PY
        return 0
    fi

    # Last-resort fallback
    LC_ALL=C tr -dc 'A-Za-z0-9' </dev/urandom | head -c 32
}

# Setup mode selection
select_setup_mode() {
    echo -e "\n${BOLD}Select setup mode:${NC}\n"
    echo "  1) ${GREEN}Quick Start${NC} - Minimal config, demo data"
    echo "  2) ${YELLOW}Standard${NC}   - Full config, production-ready"
    echo "  3) ${CYAN}Demo Mode${NC}  - Preconfigured demo environment"
    echo ""
    
    local choice
    read -p "$(echo -e "${CYAN}?${NC} Enter choice [1-3]: ")" choice
    
    case "$choice" in
        1) echo "quick" ;;
        2) echo "standard" ;;
        3) echo "demo" ;;
        *) echo "quick" ;;
    esac
}

# Collect Jira configuration
collect_jira_config() {
    echo -e "\n${BOLD}Jira Configuration${NC}\n"
    
    JIRA_URL=$(prompt_input "Jira Cloud URL (e.g., https://yourcompany.atlassian.net)" "")
    JIRA_EMAIL=$(prompt_input "Jira admin email" "")
    JIRA_API_TOKEN=$(prompt_secret "Jira API token (from id.atlassian.com)")
    
    echo ""
}

# Collect GitHub configuration
collect_github_config() {
    echo -e "\n${BOLD}GitHub Configuration${NC}\n"
    
    if prompt_yes_no "Configure GitHub integration?"; then
        GITHUB_APP_ID=$(prompt_input "GitHub App ID" "")
        GITHUB_PRIVATE_KEY_PATH=$(prompt_input "Path to GitHub App private key" "./github-app.pem")
        GITHUB_WEBHOOK_SECRET=$(prompt_input "GitHub webhook secret" "$(generate_secret)")
    else
        GITHUB_APP_ID=""
        GITHUB_PRIVATE_KEY_PATH=""
        GITHUB_WEBHOOK_SECRET=""
    fi
    
    echo ""
}

# Collect AI/LLM configuration
collect_ai_config() {
    echo -e "\n${BOLD}AI Configuration${NC}\n"
    
    echo "Select AI provider:"
    echo "  1) OpenAI (GPT-4)"
    echo "  2) Anthropic (Claude)"
    echo "  3) Azure OpenAI"
    echo ""
    
    local choice
    read -p "$(echo -e "${CYAN}?${NC} Enter choice [1-3]: ")" choice
    
    case "$choice" in
        1)
            AI_PROVIDER="openai"
            OPENAI_API_KEY=$(prompt_secret "OpenAI API key")
            AI_MODEL="gpt-4-turbo-preview"
            ;;
        2)
            AI_PROVIDER="anthropic"
            ANTHROPIC_API_KEY=$(prompt_secret "Anthropic API key")
            AI_MODEL="claude-3-opus-20240229"
            ;;
        3)
            AI_PROVIDER="azure"
            AZURE_OPENAI_KEY=$(prompt_secret "Azure OpenAI API key")
            AZURE_OPENAI_ENDPOINT=$(prompt_input "Azure OpenAI endpoint")
            AI_MODEL="gpt-4"
            ;;
        *)
            AI_PROVIDER="openai"
            OPENAI_API_KEY=$(prompt_secret "OpenAI API key")
            AI_MODEL="gpt-4-turbo-preview"
            ;;
    esac
    
    echo ""
}

# Collect Stripe configuration
collect_stripe_config() {
    echo -e "\n${BOLD}Stripe Configuration (Optional)${NC}\n"
    
    if prompt_yes_no "Configure Stripe for billing?" "n"; then
        STRIPE_SECRET_KEY=$(prompt_secret "Stripe secret key (sk_...)")
        STRIPE_WEBHOOK_SECRET=$(prompt_secret "Stripe webhook secret (whsec_...)")
        STRIPE_PUBLISHABLE_KEY=$(prompt_input "Stripe publishable key (pk_...)")
    else
        STRIPE_SECRET_KEY=""
        STRIPE_WEBHOOK_SECRET=""
        STRIPE_PUBLISHABLE_KEY=""
    fi
    
    echo ""
}

# Generate .env file
generate_env_file() {
    local env_file=".env"
    
    info "Generating $env_file..."
    
    cat > "$env_file" << EOF
# JiraFlow Environment Configuration
# Generated by setup-wizard.sh on $(date)

# =============================================================================
# CORE SETTINGS
# =============================================================================

# Application
APP_ENV=production
APP_DEBUG=false
APP_SECRET_KEY=$(generate_secret)
APP_URL=http://localhost:8000

# Database
DATABASE_URL=postgresql://jiraflow:jiraflow@db:5432/jiraflow

# Redis
REDIS_URL=redis://redis:6379/0

# =============================================================================
# JIRA CONFIGURATION
# =============================================================================

JIRA_URL=$JIRA_URL
JIRA_EMAIL=$JIRA_EMAIL
JIRA_API_TOKEN=$JIRA_API_TOKEN

# =============================================================================
# GITHUB CONFIGURATION
# =============================================================================

GITHUB_APP_ID=$GITHUB_APP_ID
GITHUB_PRIVATE_KEY_PATH=$GITHUB_PRIVATE_KEY_PATH
GITHUB_WEBHOOK_SECRET=$GITHUB_WEBHOOK_SECRET

# =============================================================================
# AI CONFIGURATION
# =============================================================================

AI_PROVIDER=$AI_PROVIDER
AI_MODEL=$AI_MODEL
EOF

    # Add provider-specific keys
    if [ -n "$OPENAI_API_KEY" ]; then
        echo "OPENAI_API_KEY=$OPENAI_API_KEY" >> "$env_file"
    fi
    
    if [ -n "$ANTHROPIC_API_KEY" ]; then
        echo "ANTHROPIC_API_KEY=$ANTHROPIC_API_KEY" >> "$env_file"
    fi
    
    if [ -n "$AZURE_OPENAI_KEY" ]; then
        echo "AZURE_OPENAI_KEY=$AZURE_OPENAI_KEY" >> "$env_file"
        echo "AZURE_OPENAI_ENDPOINT=$AZURE_OPENAI_ENDPOINT" >> "$env_file"
    fi
    
    # Add Stripe if configured
    if [ -n "$STRIPE_SECRET_KEY" ]; then
        cat >> "$env_file" << EOF

# =============================================================================
# STRIPE CONFIGURATION
# =============================================================================

STRIPE_SECRET_KEY=$STRIPE_SECRET_KEY
STRIPE_WEBHOOK_SECRET=$STRIPE_WEBHOOK_SECRET
STRIPE_PUBLISHABLE_KEY=$STRIPE_PUBLISHABLE_KEY
EOF
    fi
    
    success "Generated $env_file"
}

# Generate docker-compose.yml
generate_docker_compose() {
    local compose_file="docker-compose.yml"
    
    info "Generating $compose_file..."
    
    cat > "$compose_file" << 'EOF'
version: '3.8'

services:
  # PostgreSQL Database
  db:
    image: postgres:15-alpine
    restart: unless-stopped
    environment:
      POSTGRES_USER: jiraflow
      POSTGRES_PASSWORD: jiraflow
      POSTGRES_DB: jiraflow
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U jiraflow"]
      interval: 10s
      timeout: 5s
      retries: 5

  # Redis
  redis:
    image: redis:7-alpine
    restart: unless-stopped
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

  # JiraFlow Backend
  backend:
    build:
      context: .
      dockerfile: Dockerfile
    restart: unless-stopped
    ports:
      - "8000:8000"
    env_file:
      - .env
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_healthy
    volumes:
      - ./logs:/app/logs
    command: uvicorn jiraflow.api.app:app --host 0.0.0.0 --port 8000

  # JiraFlow Worker (Background Tasks)
  worker:
    build:
      context: .
      dockerfile: Dockerfile
    restart: unless-stopped
    env_file:
      - .env
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_healthy
    command: arq jiraflow.worker.settings.WorkerSettings

  # JiraFlow Frontend (Optional)
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    restart: unless-stopped
    ports:
      - "3000:3000"
    environment:
      - NEXT_PUBLIC_API_URL=http://localhost:8000
    depends_on:
      - backend

volumes:
  postgres_data:
  redis_data:
EOF

    success "Generated $compose_file"
}

# Setup demo mode
setup_demo_mode() {
    info "Setting up demo mode..."
    
    # Generate demo .env
    cat > ".env" << EOF
# JiraFlow Demo Environment
# WARNING: Do not use in production!

APP_ENV=development
APP_DEBUG=true
APP_SECRET_KEY=$(generate_secret)
APP_URL=http://localhost:8000

DATABASE_URL=postgresql://jiraflow:jiraflow@db:5432/jiraflow
REDIS_URL=redis://redis:6379/0

# Demo mode - no real integrations
DEMO_MODE=true
JIRA_URL=https://demo.atlassian.net
JIRA_EMAIL=demo@jiraflow.dev
JIRA_API_TOKEN=demo-token

AI_PROVIDER=mock
AI_MODEL=mock-gpt-4
EOF

    generate_docker_compose
    
    success "Demo mode configured!"
    echo ""
    info "Demo mode uses mock data and doesn't require real API keys."
}

# Run the setup
run_setup() {
    local mode="$1"
    
    case "$mode" in
        quick)
            echo -e "\n${BOLD}Quick Start Setup${NC}"
            collect_jira_config
            collect_ai_config
            generate_env_file
            generate_docker_compose
            ;;
        standard)
            echo -e "\n${BOLD}Standard Setup${NC}"
            collect_jira_config
            collect_github_config
            collect_ai_config
            collect_stripe_config
            generate_env_file
            generate_docker_compose
            ;;
        demo)
            setup_demo_mode
            ;;
    esac
}

# Start services
start_services() {
    if prompt_yes_no "Start JiraFlow services now?"; then
        info "Starting services..."
        
        if docker compose version >/dev/null 2>&1; then
            docker compose up -d
        else
            docker-compose up -d
        fi
        
        echo ""
        success "Services started!"
        echo ""
        info "JiraFlow is now running at:"
        echo "  - API:      http://localhost:8000"
        echo "  - Frontend: http://localhost:3000"
        echo "  - Docs:     http://localhost:8000/docs"
        echo ""
        info "View logs with: docker compose logs -f"
    fi
}

# Print next steps
print_next_steps() {
    echo -e "\n${BOLD}${GREEN}Setup Complete!${NC}\n"
    
    echo -e "${BOLD}Next Steps:${NC}"
    echo ""
    echo "1. Start JiraFlow:"
    echo "   docker compose up -d"
    echo ""
    echo "2. Run database migrations:"
    echo "   docker compose exec backend alembic upgrade head"
    echo ""
    echo "3. Create an admin user:"
    echo "   docker compose exec backend python -m jiraflow.cli create-admin"
    echo ""
    echo "4. Configure webhooks:"
    echo "   - Jira: Settings → Webhooks → Add"
    echo "   - GitHub: Repo → Settings → Webhooks → Add"
    echo ""
    echo "5. Open the dashboard:"
    echo "   http://localhost:3000"
    echo ""
    
    info "Documentation: https://docs.jiraflow.dev"
    info "Support: https://github.com/jiraflow/jiraflow/issues"
}

# Main function
main() {
    print_banner
    
    echo -e "${BOLD}Welcome to the JiraFlow Setup Wizard!${NC}"
    echo "This wizard will help you configure JiraFlow for your environment."
    echo ""
    
    check_prerequisites
    
    local mode=$(select_setup_mode)
    run_setup "$mode"
    
    echo ""
    start_services
    
    print_next_steps
}

# Run main
main "$@"
