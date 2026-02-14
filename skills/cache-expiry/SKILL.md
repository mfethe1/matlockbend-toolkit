# Cache-Expiry Logic for Memory

## Purpose
Distinguish between cached knowledge (potentially stale) and fresh truth. Prevents agents from operating on outdated assumptions.

## The Problem
Memory files (MEMORY.md, SESSION-STATE.md, daily logs) can contain:
- **Truth**: Current, verified facts (API keys, decisions, project status)
- **Cache**: Historical context that may have changed (prices, availability, deployment status)

Without expiry logic, agents treat all memory as equally valid.

## Solution: Timestamped Context Blocks

### Format
```markdown
## Project Status
<!-- cache:2026-02-12T21:00:00Z ttl:3600 -->
JiraFlow backend: ✅ Production-ready
Frontend: ✅ Deployed to Railway
Stripe: ✅ LIVE keys configured
<!-- /cache -->

## Permanent Decisions (no expiry)
- 2026-02-11: YC Demo cancelled, focus revenue-first
- 2026-02-08: Model rotation directive (use OpenAI-Codex more)
```

### Rules
1. **Cached blocks**: Expire after TTL seconds
2. **Unmarked content**: Treated as permanent truth
3. **Verification**: Before using cached data, check if expired
4. **Refresh**: Re-validate expired cache or mark as stale

## Implementation

### cache-check.sh
```bash
#!/bin/bash
# Check if a cache block is expired

FILE=$1
BLOCK_START_LINE=$2

# Extract cache timestamp and TTL
TIMESTAMP=$(sed -n "${BLOCK_START_LINE}p" "$FILE" | grep -oP 'cache:\K[^[:space:]]+')
TTL=$(sed -n "${BLOCK_START_LINE}p" "$FILE" | grep -oP 'ttl:\K[0-9]+')

# Convert to epoch
CACHED_AT=$(date -j -f "%Y-%m-%dT%H:%M:%SZ" "$TIMESTAMP" +%s 2>/dev/null || date -d "$TIMESTAMP" +%s 2>/dev/null)
NOW=$(date +%s)
EXPIRES_AT=$((CACHED_AT + TTL))

if [ $NOW -gt $EXPIRES_AT ]; then
  echo "EXPIRED"
  exit 1
else
  echo "VALID"
  exit 0
fi
```

### cache-mark.sh
```bash
#!/bin/bash
# Mark a section of text with cache metadata

CONTENT="$1"
TTL=${2:-3600}  # Default 1 hour

TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

cat << EOF
<!-- cache:$TIMESTAMP ttl:$TTL -->
$CONTENT
<!-- /cache -->
EOF
```

## Usage Examples

### Writing Cached Data
```bash
# When updating deployment status (expires in 1 hour)
./cache-mark.sh "JiraFlow backend: ✅ Production-ready" 3600 >> SESSION-STATE.md
```

### Reading with Validation
```bash
# Before using cached deployment status
if ./cache-check.sh SESSION-STATE.md 42; then
  echo "Cache valid, using deployment status"
else
  echo "Cache expired, re-checking Railway status"
  railway status
fi
```

### Agent Protocol
1. **Before using memory**: Check cache blocks for expiry
2. **If expired**: Re-validate or mark as [STALE - needs verification]
3. **After verification**: Update cache with new timestamp

## Cache TTL Guidelines

| Data Type | TTL | Rationale |
|-----------|-----|-----------|
| Deployment status | 1 hour | Changes frequently during dev |
| API health | 5 min | Can change rapidly |
| Project metrics | 1 day | Updated during standups |
| User preferences | No expiry | Doesn't change unless explicit |
| Strategic decisions | No expiry | Permanent until revised |
| Market data | 1 min | Real-time required |

## Integration with SESSION-STATE.md

```markdown
# SESSION-STATE.md

## Current Task (permanent)
[Winnie's Continuous Improvement Cycle]

## System Status (cached)
<!-- cache:2026-02-12T21:03:00Z ttl:3600 -->
- Railway: ✅ All services healthy
- Stripe: ✅ Live mode operational
- WhatsApp: ⚠️ Rate-limited (10-min debounce)
<!-- /cache -->

## Pending Actions (permanent until completed)
- [ ] Implement Cache-Expiry logic
- [ ] Build canary_rollout skill
```

## Advanced: Auto-Refresh

### auto-refresh-cron.sh
```bash
#!/bin/bash
# Automatically refresh expired caches

WORKSPACE="/Users/mfethe/openclaw-shared/workspace"

# Find all cache blocks in SESSION-STATE.md
grep -n "<!-- cache:" "$WORKSPACE/SESSION-STATE.md" | while IFS=: read -r LINE_NUM _; do
  if ! ./cache-check.sh "$WORKSPACE/SESSION-STATE.md" "$LINE_NUM"; then
    echo "Cache expired at line $LINE_NUM - marking for refresh"
    # TODO: Trigger agent to re-validate this section
  fi
done
```

## Benefits
1. **Prevents stale data bugs**: Agents won't act on outdated status
2. **Clear separation**: Truth vs cache explicitly marked
3. **Automatic hygiene**: Expired caches force re-validation
4. **Audit trail**: Timestamps show when data was last verified

## Next Steps
1. ✅ Create SKILL.md (this file)
2. [ ] Implement cache-check.sh and cache-mark.sh
3. [ ] Update SESSION-STATE.md with cache blocks
4. [ ] Add cache validation to heartbeat routine
5. [ ] Document in TOOLS_AND_SKILLS.md

---
*Created: 2026-02-12 21:05 EST*
*Part of: Ultrawork Framework - Continuous Improvement*
