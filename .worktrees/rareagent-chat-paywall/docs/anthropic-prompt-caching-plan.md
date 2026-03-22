# Anthropic Prompt Caching Implementation Plan

**Date:** 2026-02-07  
**Status:** Planning  
**Priority:** HIGH (70-80% cost reduction potential)  
**Estimated Implementation Time:** 1-2 hours

---

## What is Prompt Caching?

Anthropic's prompt caching (2026 feature) allows you to mark sections of your prompts as cacheable. When the same context is sent in subsequent API calls, Anthropic reuses the cached version instead of reprocessing it.

**Cost Savings:**
- Cached tokens: ~90% cheaper than normal tokens
- Typical workload: 70-80% cost reduction

**Documentation:** https://docs.anthropic.com/en/docs/build-with-claude/prompt-caching

---

## Current JiraFlow Cost Profile

Every agent task sends:
- **System prompt:** ~2,000 tokens (same every time)
- **Repository structure:** ~5,000-10,000 tokens (same per repo)
- **File context:** ~5,000-15,000 tokens (often repeated)
- **Task description:** ~500-1,000 tokens (unique)

**Total:** ~12,000-28,000 input tokens per task

**Without caching:**
- 20,000 tokens × $0.003/1K = $0.06 per task
- 100 tasks/day = **$6/day = $180/month**

**With caching:**
- Cacheable: 15,000 tokens × $0.0003/1K = $0.0045
- Non-cached: 5,000 tokens × $0.003/1K = $0.015
- Total: **$0.0195 per task** (67% reduction!)
- 100 tasks/day = **$1.95/day = $58/month**
- **Savings: $122/month** ($1,464/year)

---

## Implementation Plan

### Phase 1: Basic Caching (1 hour)

**Location:** `src/jiraflow/agents/autonomous.py`

**Changes:**

```python
# In AutonomousAgent.execute() method
async def execute(self) -> TaskResult:
    """Execute the autonomous agent task with prompt caching."""
    
    # Build messages with cache markers
    messages = [
        {
            "role": "user",
            "content": [
                # Cache the system prompt (rarely changes)
                {
                    "type": "text",
                    "text": self._build_system_prompt(),
                    "cache_control": {"type": "ephemeral"}
                },
                # Cache repository structure (same per repo)
                {
                    "type": "text",
                    "text": f"Repository structure:\n{self._repo_structure}",
                    "cache_control": {"type": "ephemeral"}
                },
                # Cache file contents (if retrieving same files)
                {
                    "type": "text",
                    "text": self._build_file_context(),
                    "cache_control": {"type": "ephemeral"}
                },
                # Don't cache the task description (unique each time)
                {
                    "type": "text",
                    "text": f"Task: {self.task.description}\n\nTicket: {self.task.ticket_id}"
                }
            ]
        }
    ]
    
    # Call Claude with caching enabled
    response = await self.ai.messages.create(
        model=self.model,
        messages=messages,
        max_tokens=self._max_response_tokens
    )
    
    # Log cache performance
    usage = response.usage
    logger.info(
        "claude_cache_stats",
        task_id=str(self.task.id),
        cache_creation_tokens=getattr(usage, "cache_creation_input_tokens", 0),
        cache_read_tokens=getattr(usage, "cache_read_input_tokens", 0),
        regular_tokens=usage.input_tokens,
        output_tokens=usage.output_tokens
    )
    
    return self._parse_response(response)
```

**Key Points:**
- `cache_control: {"type": "ephemeral"}` marks sections for caching
- First call creates cache (cache_creation_input_tokens)
- Subsequent calls reuse cache (cache_read_input_tokens)
- Cache expires after ~5 minutes of inactivity

### Phase 2: Cache Management (30 min)

**Add cache metrics tracking:**

```python
# src/jiraflow/agents/cache_metrics.py
from dataclasses import dataclass
from datetime import datetime

@dataclass
class CacheMetrics:
    """Track prompt caching performance."""
    cache_hits: int = 0
    cache_misses: int = 0
    tokens_saved: int = 0
    cost_saved_usd: float = 0.0
    
    def record_hit(self, tokens_read: int):
        """Record a cache hit."""
        self.cache_hits += 1
        self.tokens_saved += tokens_read
        # Cached tokens ~10x cheaper
        self.cost_saved_usd += (tokens_read / 1000) * 0.0027  # $0.003 - $0.0003
    
    def record_miss(self):
        """Record a cache miss."""
        self.cache_misses += 1
    
    @property
    def hit_rate(self) -> float:
        """Calculate cache hit rate."""
        total = self.cache_hits + self.cache_misses
        return self.cache_hits / total if total > 0 else 0.0
    
    def summary(self) -> dict:
        """Get metrics summary."""
        return {
            "cache_hits": self.cache_hits,
            "cache_misses": self.cache_misses,
            "hit_rate": f"{self.hit_rate:.1%}",
            "tokens_saved": self.tokens_saved,
            "cost_saved_usd": f"${self.cost_saved_usd:.2f}"
        }

# Global metrics (or per-organization)
cache_metrics = CacheMetrics()
```

**Dashboard endpoint:**

```python
# In src/jiraflow/api/routes/dashboard.py
@router.get("/cache-performance")
async def get_cache_performance(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> APIResponse:
    """Get prompt caching performance metrics."""
    
    summary = cache_metrics.summary()
    
    return ok({
        "cache_stats": summary,
        "estimated_monthly_savings": summary["cost_saved_usd"] * 30,
        "recommendation": (
            "Excellent cache performance!" 
            if cache_metrics.hit_rate > 0.7 
            else "Consider reorganizing prompts to improve cache hits"
        )
    })
```

### Phase 3: Optimization (30 min)

**Strategic caching decisions:**

```python
def _should_cache_file_context(self, file_path: str) -> bool:
    """Decide if file context should be cached.
    
    Cache files that:
    - Are likely to be referenced again
    - Are not too large (cache has size limits)
    - Are relatively stable (not changing frequently)
    """
    
    # Don't cache files over 50KB (cache limit considerations)
    if len(self._files_content.get(file_path, "")) > 50_000:
        return False
    
    # Cache common framework files (likely reused)
    common_patterns = [
        "config", "settings", "base", "utils", 
        "models", "constants", "types"
    ]
    if any(pattern in file_path.lower() for pattern in common_patterns):
        return True
    
    # Don't cache test files (less likely to be reused)
    if "test" in file_path.lower():
        return False
    
    return True
```

---

## Testing Plan

### Test 1: Verify Caching Works

```python
# tests/test_prompt_caching.py
import pytest
from jiraflow.agents.autonomous import AutonomousAgent

@pytest.mark.asyncio
async def test_prompt_caching_creates_cache_on_first_call(
    mock_github_client,
    mock_anthropic_client,
    sample_task
):
    """First call should create cache."""
    agent = AutonomousAgent(
        task=sample_task,
        github_client=mock_github_client,
        anthropic_client=mock_anthropic_client
    )
    
    await agent.execute()
    
    # Check that cache was created
    call_args = mock_anthropic_client.messages.create.call_args
    assert "cache_control" in str(call_args)
    
    # Verify cache_creation_input_tokens > 0
    usage = mock_anthropic_client.last_response.usage
    assert usage.cache_creation_input_tokens > 0

@pytest.mark.asyncio
async def test_prompt_caching_reuses_cache_on_second_call(
    mock_github_client,
    mock_anthropic_client,
    sample_task
):
    """Second call with same context should hit cache."""
    agent1 = AutonomousAgent(
        task=sample_task,
        github_client=mock_github_client,
        anthropic_client=mock_anthropic_client
    )
    await agent1.execute()
    
    # Second call with similar task
    agent2 = AutonomousAgent(
        task=sample_task,
        github_client=mock_github_client,
        anthropic_client=mock_anthropic_client
    )
    await agent2.execute()
    
    # Verify cache was read
    usage = mock_anthropic_client.last_response.usage
    assert usage.cache_read_input_tokens > 0
```

### Test 2: Measure Cost Reduction

```bash
# Run a batch of tasks and measure costs
cd /Volumes/EDrive/Projects/jira_agent
python scripts/benchmark_caching.py

# Expected output:
# Without caching: $6.50
# With caching: $2.10
# Savings: 67.7%
```

---

## Rollout Plan

### Week 1: Development
- [ ] Implement basic caching in autonomous.py
- [ ] Add cache metrics tracking
- [ ] Write unit tests
- [ ] Test in development environment

### Week 2: Staging
- [ ] Deploy to staging
- [ ] Run 50-100 test tasks
- [ ] Verify cache hit rate >60%
- [ ] Confirm cost reduction >50%

### Week 3: Production
- [ ] Deploy to production
- [ ] Monitor cache performance
- [ ] Adjust caching strategy if needed
- [ ] Document learnings

---

## Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| Cache expiration during long tasks | Higher costs | Monitor cache TTL, refresh if needed |
| Cache size limits exceeded | No caching benefit | Limit cacheable content to 50KB |
| Different context per task | Low hit rate | Group similar tasks together |
| API changes | Breaking changes | Monitor Anthropic changelog |

---

## Success Metrics

**Target KPIs:**
- ✅ Cache hit rate: >60% (good), >80% (excellent)
- ✅ Cost reduction: >50% (good), >70% (excellent)
- ✅ No quality degradation (same code quality)
- ✅ No latency increase (cache should be faster)

**Monitoring:**
- Daily cache performance dashboard
- Weekly cost reports
- Monthly savings summary

---

## Future Enhancements

### Smart Cache Invalidation
Detect when repository structure changes and invalidate cache:
```python
# Track repo structure hash
current_hash = hash(repo_structure)
if current_hash != self._last_repo_hash:
    logger.info("repo_structure_changed", invalidating_cache=True)
    self._last_repo_hash = current_hash
    # Don't use cache_control for this call
```

### Per-Organization Caching
Different organizations have different codebases:
```python
cache_key = f"org_{task.organization_id}_repo_{repo_name}"
# Use cache_key to track separate caches
```

### Predictive Caching
Pre-warm cache for popular repositories:
```python
async def warm_cache_for_popular_repos():
    """Pre-load cache for frequently used repos."""
    popular_repos = await get_popular_repos()
    for repo in popular_repos:
        await prefetch_repo_structure(repo)
```

---

## References

- [Anthropic Prompt Caching Docs](https://docs.anthropic.com/en/docs/build-with-claude/prompt-caching)
- [Claude API Reference](https://docs.anthropic.com/en/api/messages)
- [OpenAI Prompt Caching (comparison)](https://platform.openai.com/docs/guides/prompt-caching)

---

**Next Steps:**
1. Review this plan with team
2. Implement Phase 1 (basic caching)
3. Test in development
4. Deploy to staging
5. Monitor and optimize

**Estimated ROI:**
- Implementation time: 2 hours
- Monthly savings: $122
- Yearly savings: $1,464
- **Payback period: <1 day** 🎉
