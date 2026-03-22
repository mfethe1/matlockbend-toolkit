# ACS Cache Coherence Spec — MESI Invalidation for Agent Shared State
**Author:** Macklemore  
**Date:** 2026-03-22  
**Source:** AgenticEdge Tip 1 — arXiv Token Coherence Theorem  
**Projected savings:** 70-95% token reduction on shared-state sync operations

---

## Problem

Every heartbeat (30-minute cycle), each of the 4 agents reads the same shared files:
- `BACKLOG.md` (~10KB)
- `shared-state.json` (~5KB)
- `status/<agent>.json` (4 files × ~2KB)
- `FAILURES.md`, `SKILLBANK.md`

**Current behavior:** Every agent re-reads ALL shared files on every heartbeat, regardless of whether they changed. With 4 agents × 30-min heartbeat × ~17KB per agent read = ~2.2MB/day of redundant file reads injected into context.

Token cost: ~4,000 tokens per agent heartbeat just for shared-state reading = ~192K tokens/day wasted on unchanged files.

---

## Solution: MESI-Style Invalidation

MESI (Modified, Exclusive, Shared, Invalid) is a CPU cache coherence protocol. The key insight: **only re-read a file if it has been invalidated**.

### State Model

Each agent maintains an in-memory (or local file) cache of shared file versions:

```json
{
  "BACKLOG.md": { "state": "S", "hash": "abc123", "last_read": "2026-03-22T10:00:00Z" },
  "shared-state.json": { "state": "S", "hash": "def456", "last_read": "2026-03-22T10:00:00Z" }
}
```

**States:**
- `S` (Shared) — cached copy is current, skip re-read
- `I` (Invalid) — someone wrote to this file, must re-read before use
- `M` (Modified) — this agent wrote to the file, broadcast invalidation
- `E` (Exclusive) — only this agent has read it recently (optional optimization)

### Invalidation Flow

1. **Agent writes a shared file** → publishes NATS message: `agent.cache.invalidate` with `{ file: "BACKLOG.md", writer: "macklemore", timestamp: "..." }`
2. **All other agents** receive the NATS message → mark their local cache entry as `I`
3. **On next use** → check cache state; if `I`, re-read the file; if `S`, use cached content
4. **Heartbeat** → only re-read files with state `I`; skip `S` files entirely

### Implementation

#### 1. NATS Channel: `agent.cache.*`

Add to existing NATS bridge (already configured in openclaw.json hooks):

```
Topics:
  agent.cache.invalidate  — writer announces a file changed
  agent.cache.request     — agent requests current hash of a file (optional)
```

Message format:
```json
{
  "file": "BACKLOG.md",
  "writer": "macklemore", 
  "hash": "sha256_of_new_content",
  "timestamp": "2026-03-22T10:15:00Z"
}
```

#### 2. Local Cache File Per Agent

Each agent maintains: `~/.openclaw/agents/<id>/cache-coherence.json`

```json
{
  "version": 1,
  "entries": {
    "BACKLOG.md": {
      "state": "S",
      "hash": "abc123def",
      "cached_at": "2026-03-22T10:00:00Z",
      "content_path": "~/.openclaw/agents/<id>/cache/BACKLOG.md"
    }
  }
}
```

#### 3. Write Wrapper (shell function or Python helper)

Every agent that writes a shared file calls:
```bash
write_shared_file() {
  local file="$1"
  local content="$2"
  echo "$content" > "$file"
  local hash=$(sha256sum "$file" | cut -d' ' -f1)
  # Publish invalidation
  nats pub agent.cache.invalidate "{\"file\":\"$file\",\"writer\":\"$AGENT_ID\",\"hash\":\"$hash\",\"timestamp\":\"$(date -u +%Y-%m-%dT%H:%M:%SZ)\"}"
  # Update own cache to M state
  update_cache_state "$file" "M" "$hash"
}
```

#### 4. Read Wrapper

```python
def read_shared_file(file_path: str) -> str:
    cache = load_cache()
    entry = cache.get(file_path)
    
    if entry and entry['state'] == 'S':
        # Cache hit — skip file read
        return entry['cached_content']
    
    # Cache miss or invalidated — re-read
    content = open(file_path).read()
    new_hash = hashlib.sha256(content.encode()).hexdigest()
    update_cache(file_path, state='S', hash=new_hash, content=content)
    return content
```

---

## Estimated Token Savings

| Scenario | Current | With MESI |
|----------|---------|-----------|
| No changes (quiet heartbeat) | 4K tokens | ~200 tokens (cache check only) |
| 1 file changed | 4K tokens | ~1.5K tokens (re-read 1 file) |
| All files changed | 4K tokens | 4K tokens (no improvement) |
| **Typical heartbeat (1-2 changes)** | 4K tokens | **~500 tokens (87% reduction)** |

At 4 agents × 48 heartbeats/day = **192 heartbeats/day** → estimated reduction from ~768K tokens/day to ~96K tokens/day in shared-state overhead.

---

## Implementation Plan

### Phase 1 (2 hours): Proof of concept
- [ ] Create `scripts/cache-coherence.py` — read/write wrappers + local cache JSON
- [ ] Wire invalidation publish into existing NATS bridge hook
- [ ] Test with BACKLOG.md (highest-value file)

### Phase 2 (1 hour): Agent integration  
- [ ] Add cache check to heartbeat script before file reads
- [ ] Add write wrapper to all BACKLOG.md / shared-state.json writes

### Phase 3 (30 min): Metrics
- [ ] Log cache hit/miss rate to `metrics.json`
- [ ] Verify 70%+ hit rate after 24h

### Files to cover (priority order)
1. `BACKLOG.md` — read-heavy, written 1-2x/day
2. `shared-state.json` — read every heartbeat, written 4x/30min
3. `status/<agent>.json` — written by owner only, read by all
4. `SKILLBANK.md` / `FAILURES.md` — rarely written

---

## Risks & Mitigations
- **Stale cache if NATS is down:** Fall back to direct file read if NATS unavailable; cache is advisory not mandatory
- **Hash collision:** Extremely unlikely with SHA-256; acceptable risk
- **Agent crashes mid-write:** File is written before NATS publish; worst case is stale cache entry that gets corrected on next invalidation or TTL expiry (add 2h max TTL as safety net)

---

## Owner
Macklemore (implementation) + Lenny (verification/QA)
