# Auto-Approval Design for Tailscale Connections

## Current Pairing Flow Analysis

When a device connects to the gateway via WebSocket:

1. Device sends a `connect` frame with deviceId, publicKey, role, scopes
2. Gateway calls `requestDevicePairing()` creating a pending request  
3. **Key field**: `silent: isLocalClient` — if `true`, gateway **auto-approves immediately**
4. If `silent: false`, gateway returns `NOT_PAIRED` error → requires CLI `openclaw devices approve`

### Auto-Approval Path (already exists!)

```javascript
// gateway-cli-CRiBIFy7.js:18417
silent: isLocalClient

// line 18420-18430
if (pairing.request.silent === true) {
    const approved = await approveDevicePairing(pairing.request.requestId);
    // Auto-approved! No CLI needed.
}
```

### How `isLocalClient` is Determined

```javascript
// line 18005
const isLocalClient = isLocalDirectRequest(upgradeReq, trustedProxies);
```

`isLocalDirectRequest` (auth-CN3K_86O.js:154) returns `true` when:
1. The **resolved client IP is loopback** (127.0.0.1/::1), AND
2. The **Host header** is `localhost`, `127.0.0.1`, `::1`, or ends with `.ts.net`, AND
3. Either no proxy headers present, OR the remote is a trusted proxy

### Why Direct Tailscale Doesn't Auto-Approve

A direct Tailscale connection (e.g., from 100.66.54.22) has:
- Remote IP: `100.x.x.x` (NOT loopback) → `isLocalClient = false`
- Adding Tailscale IPs to `trustedProxies` doesn't help because `trustedProxies` only makes the gateway look at `X-Forwarded-For` headers — the resolved IP still won't be loopback

## Solution: Use Tailscale Serve Mode ✅

OpenClaw has **built-in Tailscale Serve integration**. When enabled:

1. Gateway binds to `127.0.0.1` (loopback)
2. Tailscale Serve proxies `https://<machine>.ts.net` → `127.0.0.1:<port>`
3. Connections arrive as loopback with `.ts.net` Host header
4. `isLocalDirectRequest` returns `true` → `silent: true` → **auto-approved!**

### Setup

```bash
openclaw config edit
```

Add:
```yaml
gateway:
  tailscale:
    mode: serve        # or "funnel" for public access
  bind: loopback       # required for tailscale serve
```

Restart:
```bash
openclaw gateway restart
```

The gateway will:
- Bind to 127.0.0.1
- Run `tailscale serve` to expose it at `https://<machine>.ts.net`
- Auto-approve any connection coming through that URL

### iOS App Connection

The iOS app connects to: `wss://<machine>.ts.net/ws` (or whatever path the gateway uses)

This gives you HTTPS + auto-approval with zero code changes to OpenClaw.

---

## Alternative Solutions

### Option A: Gateway Code Change — Auto-Approve from Tailscale IPs

Modify the `silent` determination to also check for Tailscale IPs:

```javascript
// Proposed change in gateway pairing logic
const isTailscaleClient = /^100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\./.test(clientIp);
silent: isLocalClient || isTailscaleClient
```

Or add a config option:
```yaml
gateway:
  nodes:
    autoApproveFromPrivateNetworks: true  # auto-approve 100.64.0.0/10, 10.x, 192.168.x
```

**Pros**: Works with direct IP connections (no Tailscale Serve needed)
**Cons**: Requires OpenClaw code change

### Option B: Pre-Shared Pairing Token

Generate a one-time or permanent pairing token on the gateway:
```bash
openclaw devices pair-token generate
# → abc123-def456
```

iOS app sends this token during connect. Gateway recognizes it and auto-approves.

**Pros**: Explicit authorization, works from any network
**Cons**: Requires OpenClaw code change + token management

### Option C: Script-Based Auto-Approval

Run a background script that watches for pending pairings and auto-approves Tailscale IPs:

```bash
#!/bin/bash
while true; do
  openclaw devices list --json | jq -r '.pending[] | select(.remoteIp | test("^100\\.")) | .requestId' | while read id; do
    openclaw devices approve "$id"
  done
  sleep 2
done
```

**Pros**: No code changes needed
**Cons**: Hacky, 2-second delay, requires script to be running

---

## Recommendation

### Best Path: Tailscale Serve (Option 0)

Use the **built-in Tailscale Serve mode**. It's already implemented, gives you:
- ✅ Auto-approval (connections appear local)
- ✅ HTTPS/TLS via Tailscale certs
- ✅ DNS name (`<machine>.ts.net`)
- ✅ No code changes
- ✅ No tokens to manage

### Setup Steps for Mike's Mac Mini

1. Ensure Tailscale is installed and running on the Mac mini
2. Run:
   ```bash
   openclaw config edit
   ```
3. Set:
   ```yaml
   gateway:
     bind: loopback
     tailscale:
       mode: serve
   ```
4. Restart:
   ```bash
   openclaw gateway restart
   ```
5. The gateway logs should show: `tailscale serve enabled: https://michaels-mac-mini.ts.net`

### iOS App Deep Link Flow

1. Telegram deep link: `openclaw://connect?url=wss://michaels-mac-mini.ts.net`
2. iOS app opens, connects to the `.ts.net` URL via Tailscale
3. Connection arrives at gateway as loopback → `isLocalClient = true`
4. Both node + operator roles auto-approved
5. Connected! No CLI commands needed ✅

### If Tailscale Serve Won't Work

If you need direct IP connections (e.g., `100.66.54.22:4444`), then **Option A** (code change) is the right path. I'd recommend proposing a PR to OpenClaw adding:

```yaml
gateway:
  autoApprovePrivateNetworks: true  # auto-approve RFC1918 + CGNAT
```

This would modify the `silent` flag to also be `true` when the client IP is in a private/Tailscale range.
