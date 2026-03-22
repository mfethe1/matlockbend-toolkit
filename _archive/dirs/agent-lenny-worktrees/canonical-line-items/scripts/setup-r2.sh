#!/bin/bash
# R2 Setup Script for BuildBid
# Run this after getting API keys from Cloudflare dashboard
#
# Step 1: Go to https://dash.cloudflare.com/f5ed727392de923c7733b37190849bd2/r2/overview
# Step 2: Click "Create Bucket" → name: "buildbid-uploads" → Create
# Step 3: Click "Manage R2 API Tokens" (left sidebar) → "Create API Token"
#         - Token name: "buildbid-uploads"
#         - Permissions: Object Read & Write
#         - Bucket: buildbid-uploads
#         - Click "Create API Token"
#         - Copy the Access Key ID and Secret Access Key
# Step 4: Run this script with the values

set -e

R2_ACCOUNT_ID="f5ed727392de923c7733b37190849bd2"
R2_BUCKET_NAME="buildbid-uploads"

if [ -z "$1" ] || [ -z "$2" ]; then
    echo "Usage: ./setup-r2.sh <ACCESS_KEY_ID> <SECRET_ACCESS_KEY>"
    echo ""
    echo "Get these from: https://dash.cloudflare.com/f5ed727392de923c7733b37190849bd2/r2/api-tokens"
    exit 1
fi

R2_ACCESS_KEY_ID="$1"
R2_SECRET_ACCESS_KEY="$2"

echo "Setting R2 env vars on Railway..."

RAILWAY_TOKEN=84d35843-1a81-4760-b7cf-de0fbd0bb281
SERVICE=132e0807-8ee2-4271-914a-20ed0e88cf1b

railway variables set \
    R2_ACCOUNT_ID="$R2_ACCOUNT_ID" \
    R2_ACCESS_KEY_ID="$R2_ACCESS_KEY_ID" \
    R2_SECRET_ACCESS_KEY="$R2_SECRET_ACCESS_KEY" \
    R2_BUCKET_NAME="$R2_BUCKET_NAME" \
    --service "$SERVICE"

echo "✅ R2 configured on Railway!"
echo "Run 'railway up' to deploy with R2 support."
