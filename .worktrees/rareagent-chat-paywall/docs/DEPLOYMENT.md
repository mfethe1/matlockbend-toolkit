# JiraFlow Deployment Guide

**Version**: 1.0.0  
**Last Updated**: January 2026

This guide covers deploying JiraFlow to production environments including Docker, Kubernetes, AWS, GCP, and Azure.

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Configuration](#configuration)
3. [Docker Deployment](#docker-deployment)
4. [Kubernetes Deployment](#kubernetes-deployment)
5. [AWS Deployment](#aws-deployment)
6. [GCP Deployment](#gcp-deployment)
7. [Azure Deployment](#azure-deployment)
8. [Database Setup](#database-setup)
9. [Monitoring & Observability](#monitoring--observability)
10. [Security Hardening](#security-hardening)
11. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### Required Services

- **PostgreSQL 14+** - Primary database
- **Redis 7+** - Caching and job queues
- **SMTP Server** - Email notifications (optional)

### Required Integrations

- **Jira Cloud/Server** - OAuth 2.0 credentials
- **GitHub** - GitHub App installation
- **Stripe** - Payment processing (for billing)
- **OpenAI/Anthropic** - AI provider API key

### Minimum Requirements

| Component | CPU | Memory | Storage |
|-----------|-----|--------|---------|
| API Server | 2 cores | 2GB | 20GB |
| Worker | 2 cores | 4GB | 20GB |
| PostgreSQL | 2 cores | 4GB | 100GB |
| Redis | 1 core | 1GB | 10GB |

---

## Configuration

### Environment Variables

Create a `.env` file with the following configuration:

```bash
# Application
APP_NAME=jiraflow
APP_VERSION=1.0.0
ENVIRONMENT=production
SECRET_KEY=<generate-secure-32-byte-key>
DEBUG=false

# Server
HOST=0.0.0.0
PORT=8080
WORKERS=4
LOG_LEVEL=info
LOG_FORMAT=json

# Database
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/jiraflow
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=10

# Redis
REDIS_URL=redis://localhost:6379/0

# Jira Integration
JIRA_CLIENT_ID=<your-jira-client-id>
JIRA_CLIENT_SECRET=<your-jira-client-secret>
JIRA_WEBHOOK_SECRET=<your-webhook-secret>

# GitHub Integration
GITHUB_APP_ID=<your-github-app-id>
GITHUB_APP_PRIVATE_KEY=<base64-encoded-private-key>
GITHUB_WEBHOOK_SECRET=<your-webhook-secret>

# AI Provider
AI_PROVIDER=openai  # or anthropic
OPENAI_API_KEY=<your-openai-api-key>
# ANTHROPIC_API_KEY=<your-anthropic-api-key>

# Billing (Stripe)
STRIPE_SECRET_KEY=<your-stripe-secret-key>
STRIPE_PUBLISHABLE_KEY=<your-stripe-publishable-key>
STRIPE_WEBHOOK_SECRET=<your-webhook-secret>

# Auth
JWT_SECRET_KEY=<generate-secure-key>
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24

# SSO (Optional)
SSO_ENABLED=false
# SAML_METADATA_URL=https://your-idp.com/metadata

# Email (Optional)
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USER=noreply@jiraflow.io
SMTP_PASSWORD=<smtp-password>
FROM_EMAIL=noreply@jiraflow.io

# Monitoring
SENTRY_DSN=<your-sentry-dsn>
PROMETHEUS_ENABLED=true
```

### Secret Management

For production, use a secrets manager:

- **AWS**: AWS Secrets Manager or Parameter Store
- **GCP**: Secret Manager
- **Azure**: Key Vault
- **Kubernetes**: Sealed Secrets or External Secrets Operator

---

## Docker Deployment

### Production Docker Compose

Create `docker-compose.prod.yml`:

```yaml
version: '3.8'

services:
  api:
    image: jiraflow/api:${VERSION:-latest}
    restart: always
    ports:
      - "8080:8080"
    environment:
      - DATABASE_URL=postgresql+asyncpg://jiraflow:${DB_PASSWORD}@postgres:5432/jiraflow
      - REDIS_URL=redis://redis:6379/0
    env_file:
      - .env
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8080/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s
    deploy:
      replicas: 2
      resources:
        limits:
          cpus: '2'
          memory: 2G
        reservations:
          cpus: '1'
          memory: 1G
    logging:
      driver: "json-file"
      options:
        max-size: "100m"
        max-file: "5"

  worker:
    image: jiraflow/worker:${VERSION:-latest}
    restart: always
    command: arq jiraflow.worker.queue.WorkerSettings
    environment:
      - DATABASE_URL=postgresql+asyncpg://jiraflow:${DB_PASSWORD}@postgres:5432/jiraflow
      - REDIS_URL=redis://redis:6379/0
    env_file:
      - .env
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    deploy:
      replicas: 2
      resources:
        limits:
          cpus: '2'
          memory: 4G
        reservations:
          cpus: '1'
          memory: 2G

  postgres:
    image: postgres:15-alpine
    restart: always
    environment:
      POSTGRES_USER: jiraflow
      POSTGRES_PASSWORD: ${DB_PASSWORD}
      POSTGRES_DB: jiraflow
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./init.sql:/docker-entrypoint-initdb.d/init.sql
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U jiraflow"]
      interval: 10s
      timeout: 5s
      retries: 5
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 4G

  redis:
    image: redis:7-alpine
    restart: always
    command: redis-server --appendonly yes --maxmemory 512mb --maxmemory-policy allkeys-lru
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

  nginx:
    image: nginx:alpine
    restart: always
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./certs:/etc/nginx/certs:ro
    depends_on:
      - api

  prometheus:
    image: prom/prometheus:v2.45.0
    restart: always
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--storage.tsdb.retention.time=30d'
    ports:
      - "9090:9090"

  grafana:
    image: grafana/grafana:10.0.0
    restart: always
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=${GRAFANA_PASSWORD}
    volumes:
      - grafana_data:/var/lib/grafana
      - ./grafana/dashboards:/etc/grafana/provisioning/dashboards
    ports:
      - "3000:3000"
    depends_on:
      - prometheus

volumes:
  postgres_data:
  redis_data:
  prometheus_data:
  grafana_data:
```

### Building Docker Images

```dockerfile
# Dockerfile
FROM python:3.11-slim as builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY pyproject.toml .
RUN pip install --no-cache-dir build && \
    pip wheel --no-cache-dir --wheel-dir /wheels .

# Production image
FROM python:3.11-slim

WORKDIR /app

# Install runtime dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy wheels and install
COPY --from=builder /wheels /wheels
RUN pip install --no-cache-dir /wheels/*.whl && rm -rf /wheels

# Copy application code
COPY src/ ./src/
COPY alembic/ ./alembic/
COPY alembic.ini .

# Create non-root user
RUN useradd -m -u 1000 jiraflow
USER jiraflow

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8080/health || exit 1

EXPOSE 8080

CMD ["uvicorn", "jiraflow.api.app:create_app", "--host", "0.0.0.0", "--port", "8080", "--factory"]
```

### Deployment Commands

```bash
# Build images
docker compose -f docker-compose.prod.yml build

# Start services
docker compose -f docker-compose.prod.yml up -d

# Run database migrations
docker compose -f docker-compose.prod.yml exec api alembic upgrade head

# View logs
docker compose -f docker-compose.prod.yml logs -f api worker

# Scale workers
docker compose -f docker-compose.prod.yml up -d --scale worker=4

# Rolling update
docker compose -f docker-compose.prod.yml pull
docker compose -f docker-compose.prod.yml up -d --no-deps api worker
```

---

## Kubernetes Deployment

### Helm Chart Structure

```
helm/jiraflow/
├── Chart.yaml
├── values.yaml
├── templates/
│   ├── deployment-api.yaml
│   ├── deployment-worker.yaml
│   ├── service.yaml
│   ├── ingress.yaml
│   ├── configmap.yaml
│   ├── secret.yaml
│   ├── hpa.yaml
│   └── pdb.yaml
```

### Values Configuration

```yaml
# values.yaml
replicaCount:
  api: 3
  worker: 2

image:
  repository: jiraflow/api
  tag: "1.0.0"
  pullPolicy: IfNotPresent

service:
  type: ClusterIP
  port: 8080

ingress:
  enabled: true
  className: nginx
  annotations:
    cert-manager.io/cluster-issuer: letsencrypt-prod
    nginx.ingress.kubernetes.io/rate-limit: "100"
  hosts:
    - host: api.jiraflow.io
      paths:
        - path: /
          pathType: Prefix
  tls:
    - secretName: jiraflow-tls
      hosts:
        - api.jiraflow.io

resources:
  api:
    limits:
      cpu: 2000m
      memory: 2Gi
    requests:
      cpu: 500m
      memory: 512Mi
  worker:
    limits:
      cpu: 2000m
      memory: 4Gi
    requests:
      cpu: 500m
      memory: 1Gi

autoscaling:
  enabled: true
  minReplicas: 2
  maxReplicas: 10
  targetCPUUtilizationPercentage: 70
  targetMemoryUtilizationPercentage: 80

postgresql:
  enabled: true
  auth:
    postgresPassword: ""  # Set via --set
    database: jiraflow
  primary:
    persistence:
      size: 100Gi
      storageClass: gp3

redis:
  enabled: true
  auth:
    enabled: true
    password: ""  # Set via --set
  master:
    persistence:
      size: 10Gi

serviceMonitor:
  enabled: true
  interval: 30s
```

### API Deployment

```yaml
# templates/deployment-api.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ include "jiraflow.fullname" . }}-api
  labels:
    app: jiraflow
    component: api
spec:
  replicas: {{ .Values.replicaCount.api }}
  selector:
    matchLabels:
      app: jiraflow
      component: api
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  template:
    metadata:
      labels:
        app: jiraflow
        component: api
      annotations:
        prometheus.io/scrape: "true"
        prometheus.io/port: "8080"
        prometheus.io/path: "/metrics"
    spec:
      serviceAccountName: jiraflow
      securityContext:
        runAsNonRoot: true
        runAsUser: 1000
        fsGroup: 1000
      containers:
        - name: api
          image: "{{ .Values.image.repository }}:{{ .Values.image.tag }}"
          imagePullPolicy: {{ .Values.image.pullPolicy }}
          ports:
            - containerPort: 8080
              protocol: TCP
          envFrom:
            - configMapRef:
                name: {{ include "jiraflow.fullname" . }}-config
            - secretRef:
                name: {{ include "jiraflow.fullname" . }}-secrets
          readinessProbe:
            httpGet:
              path: /ready
              port: 8080
            initialDelaySeconds: 10
            periodSeconds: 10
            timeoutSeconds: 5
            failureThreshold: 3
          livenessProbe:
            httpGet:
              path: /health
              port: 8080
            initialDelaySeconds: 30
            periodSeconds: 30
            timeoutSeconds: 10
            failureThreshold: 3
          startupProbe:
            httpGet:
              path: /startup
              port: 8080
            initialDelaySeconds: 10
            periodSeconds: 5
            timeoutSeconds: 5
            failureThreshold: 30
          resources:
            {{- toYaml .Values.resources.api | nindent 12 }}
      topologySpreadConstraints:
        - maxSkew: 1
          topologyKey: topology.kubernetes.io/zone
          whenUnsatisfiable: ScheduleAnyway
          labelSelector:
            matchLabels:
              app: jiraflow
              component: api
```

### Deploy with Helm

```bash
# Add secrets
kubectl create secret generic jiraflow-secrets \
  --from-env-file=.env.production

# Install/upgrade
helm upgrade --install jiraflow ./helm/jiraflow \
  --namespace jiraflow \
  --create-namespace \
  --set postgresql.auth.postgresPassword=$DB_PASSWORD \
  --set redis.auth.password=$REDIS_PASSWORD \
  -f values-production.yaml

# Check status
kubectl -n jiraflow get pods
kubectl -n jiraflow get svc

# Run migrations
kubectl -n jiraflow exec -it deploy/jiraflow-api -- alembic upgrade head
```

---

## AWS Deployment

### Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                         Route 53                             │
│                    (DNS & Health Checks)                     │
└─────────────────────────┬───────────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────┐
│                    CloudFront (CDN)                          │
│                   + WAF (Rate Limiting)                      │
└─────────────────────────┬───────────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────┐
│              Application Load Balancer                       │
│                    (TLS Termination)                         │
└──────────┬─────────────────────────────────┬────────────────┘
           │                                 │
┌──────────▼──────────┐           ┌──────────▼──────────┐
│    ECS Fargate      │           │    ECS Fargate      │
│   (API Containers)  │           │ (Worker Containers) │
└──────────┬──────────┘           └──────────┬──────────┘
           │                                 │
           └─────────────┬───────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│                      VPC Private Subnets                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │ RDS Postgres │  │ ElastiCache  │  │  Secrets     │       │
│  │   (Primary)  │  │   (Redis)    │  │  Manager     │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
└─────────────────────────────────────────────────────────────┘
```

### Terraform Configuration

```hcl
# main.tf
provider "aws" {
  region = var.aws_region
}

# VPC
module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"
  version = "5.0.0"

  name = "jiraflow-vpc"
  cidr = "10.0.0.0/16"

  azs             = ["us-east-1a", "us-east-1b", "us-east-1c"]
  private_subnets = ["10.0.1.0/24", "10.0.2.0/24", "10.0.3.0/24"]
  public_subnets  = ["10.0.101.0/24", "10.0.102.0/24", "10.0.103.0/24"]

  enable_nat_gateway = true
  single_nat_gateway = false

  tags = {
    Environment = var.environment
    Project     = "jiraflow"
  }
}

# RDS PostgreSQL
module "rds" {
  source  = "terraform-aws-modules/rds/aws"
  version = "6.0.0"

  identifier = "jiraflow-db"

  engine               = "postgres"
  engine_version       = "15.3"
  family               = "postgres15"
  major_engine_version = "15"
  instance_class       = "db.r6g.large"

  allocated_storage     = 100
  max_allocated_storage = 500

  db_name  = "jiraflow"
  username = "jiraflow"
  port     = 5432

  multi_az               = true
  db_subnet_group_name   = module.vpc.database_subnet_group
  vpc_security_group_ids = [module.security_group_rds.security_group_id]

  backup_retention_period = 30
  deletion_protection     = true

  performance_insights_enabled = true
  monitoring_interval         = 60

  parameters = [
    {
      name  = "max_connections"
      value = "200"
    }
  ]
}

# ElastiCache Redis
resource "aws_elasticache_replication_group" "redis" {
  replication_group_id       = "jiraflow-redis"
  description                = "JiraFlow Redis cluster"
  node_type                  = "cache.r6g.large"
  num_cache_clusters         = 2
  port                       = 6379
  parameter_group_name       = "default.redis7"
  automatic_failover_enabled = true
  at_rest_encryption_enabled = true
  transit_encryption_enabled = true
  subnet_group_name          = aws_elasticache_subnet_group.redis.name
  security_group_ids         = [module.security_group_redis.security_group_id]
}

# ECS Cluster
resource "aws_ecs_cluster" "main" {
  name = "jiraflow-cluster"

  setting {
    name  = "containerInsights"
    value = "enabled"
  }
}

# ECS Service - API
resource "aws_ecs_service" "api" {
  name            = "jiraflow-api"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.api.arn
  desired_count   = 3
  launch_type     = "FARGATE"

  network_configuration {
    subnets         = module.vpc.private_subnets
    security_groups = [module.security_group_ecs.security_group_id]
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.api.arn
    container_name   = "api"
    container_port   = 8080
  }

  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }
}
```

### Deploy Commands

```bash
# Initialize Terraform
terraform init

# Plan
terraform plan -var-file=production.tfvars -out=tfplan

# Apply
terraform apply tfplan

# Get outputs
terraform output -json > outputs.json
```

---

## GCP Deployment

### Architecture (Cloud Run + Cloud SQL)

```yaml
# cloudbuild.yaml
steps:
  # Build container image
  - name: 'gcr.io/cloud-builders/docker'
    args: ['build', '-t', 'gcr.io/$PROJECT_ID/jiraflow:$COMMIT_SHA', '.']

  # Push to Container Registry
  - name: 'gcr.io/cloud-builders/docker'
    args: ['push', 'gcr.io/$PROJECT_ID/jiraflow:$COMMIT_SHA']

  # Deploy to Cloud Run
  - name: 'gcr.io/google.com/cloudsdktool/cloud-sdk'
    entrypoint: gcloud
    args:
      - 'run'
      - 'deploy'
      - 'jiraflow-api'
      - '--image'
      - 'gcr.io/$PROJECT_ID/jiraflow:$COMMIT_SHA'
      - '--region'
      - 'us-central1'
      - '--platform'
      - 'managed'
      - '--allow-unauthenticated'
      - '--set-cloudsql-instances'
      - '$PROJECT_ID:us-central1:jiraflow-db'
      - '--set-secrets'
      - 'DATABASE_URL=jiraflow-db-url:latest'
      - '--min-instances'
      - '2'
      - '--max-instances'
      - '10'
      - '--memory'
      - '2Gi'
      - '--cpu'
      - '2'
```

### GCP Terraform

```hcl
# Cloud SQL
resource "google_sql_database_instance" "main" {
  name             = "jiraflow-db"
  database_version = "POSTGRES_15"
  region           = var.region

  settings {
    tier              = "db-custom-2-8192"
    availability_type = "REGIONAL"

    backup_configuration {
      enabled                        = true
      start_time                     = "02:00"
      point_in_time_recovery_enabled = true
      transaction_log_retention_days = 7
      backup_retention_settings {
        retained_backups = 30
      }
    }

    ip_configuration {
      ipv4_enabled    = false
      private_network = google_compute_network.vpc.id
    }

    insights_config {
      query_insights_enabled = true
    }
  }

  deletion_protection = true
}

# Cloud Run
resource "google_cloud_run_service" "api" {
  name     = "jiraflow-api"
  location = var.region

  template {
    spec {
      containers {
        image = "gcr.io/${var.project_id}/jiraflow:${var.image_tag}"

        resources {
          limits = {
            cpu    = "2000m"
            memory = "2Gi"
          }
        }

        env {
          name = "DATABASE_URL"
          value_from {
            secret_key_ref {
              name = google_secret_manager_secret.db_url.secret_id
              key  = "latest"
            }
          }
        }
      }

      container_concurrency = 80
      timeout_seconds       = 300
    }

    metadata {
      annotations = {
        "autoscaling.knative.dev/minScale"      = "2"
        "autoscaling.knative.dev/maxScale"      = "10"
        "run.googleapis.com/cloudsql-instances" = google_sql_database_instance.main.connection_name
      }
    }
  }

  traffic {
    percent         = 100
    latest_revision = true
  }
}
```

---

## Azure Deployment

### Azure Container Apps

```bicep
// main.bicep
param location string = resourceGroup().location
param environmentName string = 'jiraflow-env'

// Container Apps Environment
resource environment 'Microsoft.App/managedEnvironments@2023-05-01' = {
  name: environmentName
  location: location
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logAnalytics.properties.customerId
        sharedKey: logAnalytics.listKeys().primarySharedKey
      }
    }
  }
}

// API Container App
resource apiApp 'Microsoft.App/containerApps@2023-05-01' = {
  name: 'jiraflow-api'
  location: location
  properties: {
    managedEnvironmentId: environment.id
    configuration: {
      ingress: {
        external: true
        targetPort: 8080
        transport: 'auto'
      }
      secrets: [
        {
          name: 'database-url'
          value: databaseUrl
        }
      ]
    }
    template: {
      containers: [
        {
          image: 'jiraflow.azurecr.io/api:latest'
          name: 'api'
          resources: {
            cpu: json('2')
            memory: '4Gi'
          }
          env: [
            {
              name: 'DATABASE_URL'
              secretRef: 'database-url'
            }
          ]
          probes: [
            {
              type: 'Liveness'
              httpGet: {
                path: '/health'
                port: 8080
              }
            }
            {
              type: 'Readiness'
              httpGet: {
                path: '/ready'
                port: 8080
              }
            }
          ]
        }
      ]
      scale: {
        minReplicas: 2
        maxReplicas: 10
        rules: [
          {
            name: 'http-scaling'
            http: {
              metadata: {
                concurrentRequests: '100'
              }
            }
          }
        ]
      }
    }
  }
}
```

---

## Database Setup

### Run Migrations

```bash
# Local development
alembic upgrade head

# Docker
docker exec -it jiraflow-api alembic upgrade head

# Kubernetes
kubectl exec -it deploy/jiraflow-api -- alembic upgrade head
```

### Backup Strategy

```bash
# PostgreSQL backup
pg_dump -h $DB_HOST -U jiraflow -Fc jiraflow > backup_$(date +%Y%m%d).dump

# Restore
pg_restore -h $DB_HOST -U jiraflow -d jiraflow backup_20240115.dump
```

---

## Monitoring & Observability

### Prometheus Configuration

```yaml
# prometheus.yml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

scrape_configs:
  - job_name: 'jiraflow-api'
    static_configs:
      - targets: ['api:8080']
    metrics_path: '/metrics'

  - job_name: 'jiraflow-worker'
    static_configs:
      - targets: ['worker:8080']

alerting:
  alertmanagers:
    - static_configs:
        - targets: ['alertmanager:9093']

rule_files:
  - 'alerts/*.yml'
```

### Alert Rules

```yaml
# alerts/jiraflow.yml
groups:
  - name: jiraflow
    rules:
      - alert: HighErrorRate
        expr: rate(http_requests_total{status=~"5.."}[5m]) / rate(http_requests_total[5m]) > 0.05
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: High error rate detected

      - alert: HighLatency
        expr: histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m])) > 2
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: P95 latency above 2 seconds

      - alert: WorkerQueueBacklog
        expr: arq_jobs_pending > 1000
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: Worker queue backlog growing
```

---

## Security Hardening

### Production Checklist

- [ ] TLS/HTTPS only (redirect HTTP)
- [ ] Secure headers (HSTS, CSP, X-Frame-Options)
- [ ] Rate limiting enabled
- [ ] WAF configured (AWS WAF, Cloudflare)
- [ ] Secrets in secrets manager (not env files)
- [ ] Database encrypted at rest
- [ ] Redis AUTH enabled + TLS
- [ ] Non-root container user
- [ ] Network policies (Kubernetes)
- [ ] Regular security scans (Trivy, Snyk)
- [ ] Audit logging enabled
- [ ] RBAC configured

### Nginx Security Config

```nginx
# Security headers
add_header X-Frame-Options "SAMEORIGIN" always;
add_header X-Content-Type-Options "nosniff" always;
add_header X-XSS-Protection "1; mode=block" always;
add_header Referrer-Policy "strict-origin-when-cross-origin" always;
add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline';" always;
add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;

# Rate limiting
limit_req_zone $binary_remote_addr zone=api:10m rate=100r/s;
limit_req zone=api burst=200 nodelay;
```

---

## Troubleshooting

### Common Issues

**API not starting**
```bash
# Check logs
docker logs jiraflow-api --tail 100
kubectl logs deploy/jiraflow-api

# Check environment
docker exec jiraflow-api env | grep -i database
```

**Database connection issues**
```bash
# Test connection
docker exec jiraflow-api python -c "from jiraflow.core.database import engine; print(engine.url)"

# Check PostgreSQL
psql -h $DB_HOST -U jiraflow -c "SELECT 1"
```

**Worker not processing jobs**
```bash
# Check Redis connection
docker exec jiraflow-worker redis-cli -h redis ping

# Check queue status
docker exec jiraflow-worker python -c "import redis; r=redis.from_url('redis://redis:6379'); print(r.llen('arq:queue'))"
```

**High memory usage**
```bash
# Check memory
docker stats jiraflow-api jiraflow-worker

# Reduce worker concurrency
WORKER_CONCURRENCY=4  # Default is 10
```

### Log Levels

Set `LOG_LEVEL` environment variable:
- `debug` - Verbose debugging
- `info` - Standard operation (default)
- `warning` - Warnings only
- `error` - Errors only

---

## Support

- **Documentation**: https://docs.jiraflow.io
- **GitHub Issues**: https://github.com/jiraflow/jiraflow/issues
- **Discord**: https://discord.gg/jiraflow
- **Email**: support@jiraflow.io
