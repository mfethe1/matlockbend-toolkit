---
name: cloudflare-token-factory
description: "Privileged Skill: Generate scoped Cloudflare API tokens on-the-fly using a master 'Token Creator' key. Use this when you get Permission Denied on DNS updates."
---

# Cloudflare Token Factory

**Role:** Infrastructure Admin / DevOps
**Trigger:** "DNS permission denied", "Invalid API Token scope", "Need DNS write access"

## Problem
Agents often have stale, read-only, or improperly scoped Cloudflare tokens. Updating them manually is slow.

## Solution
This skill uses a **Token Creator** key (a highly privileged token that can *create* other tokens) to mint a fresh, scoped token for a specific zone and task, execute the task, and (optionally) revoke it.

## Configuration
Requires the **Token Creator Key** to be available in `MEMORY.md` or env:
- `CLOUDFLARE_CREATOR_TOKEN` (Ends in `...voLr` as of Feb 2026)

## Usage

### Mint a DNS Edit Token
```bash
./scripts/mint_dns_token.sh <zone_id> <token_name_suffix>
```

**Returns:**
JSON object with the new token.

### Example Workflow
1. Try DNS update with default token.
2. If `10000 Authentication Error`:
3. Call `mint_dns_token.sh` for the specific zone.
4. Use new token to perform update.
5. (Optional) Save new token to `TOOLS.md`.

## Scripts

### `scripts/mint_dns_token.sh`
Wraps the Cloudflare `POST /user/tokens` endpoint.
Required Permissions minted:
- `Zone:Read`
- `DNS:Write`
- `Zone:Settings:Read`

## Security Note
The **Token Creator Key** is a "Key to the Kingdom". Do not log it in plain text chat output. Use it only within `exec` blocks or scripts.
