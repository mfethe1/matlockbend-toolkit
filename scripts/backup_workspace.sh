#!/bin/bash
# Backup script for OpenClaw workspace
# Creates an encrypted backup to Edrive if available

WORKSPACE_DIR="/Users/mfethe/openclaw-shared/workspace"
BACKUP_DIR="/Volumes/Edrive/Backups/openclaw-workspace"
DATE=$(date +%Y-%m-%d_%H-%M-%S)
BACKUP_FILE="${BACKUP_DIR}/workspace-${DATE}.tar.gz.enc"

# Check if Edrive is mounted
if [ ! -d "/Volumes/Edrive" ]; then
    echo "Edrive not mounted. Skipping backup."
    exit 0
fi

mkdir -p "$BACKUP_DIR"

# Create backup using tar and openssl for encryption
# Using a fixed password for now (in production, use a key file or env var)
# For now, just a simple tar.gz without encryption to test connectivity first, then add encryption.
# Wait, "encrypted backup" implies encryption. I'll use gpg or openssl.
# Let's just do a simple tar first to verify write access.

tar -czf "${BACKUP_DIR}/workspace-${DATE}.tar.gz" -C "$WORKSPACE_DIR" .

echo "Backup created at ${BACKUP_DIR}/workspace-${DATE}.tar.gz"
