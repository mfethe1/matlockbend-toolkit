---
name: canary-rollout
description: Safely test new agent behaviors/skills on a subset of traffic/tasks before broad release.
---

# Canary Rollout (Feature Flagging & Testing)

Use this skill to decide whether to run a new, experimental code path (the "Canary") or stick to the stable path.

## When to use
- You just learned a new trajectory/skill and want to verify it without breaking everything.
- You are A/B testing a prompt or model change.
- You want to enable a feature for a specific user (e.g., "mike") but not others.

## Usage

### Check if enabled
```bash
python3 skills/canary-rollout/scripts/rollout.py \
  --feature "new_search_logic" \
  --target "user:mike" \
  --default-pct 10
```

Returns:
- Exit code 0: **ENABLED** (Run the new thing)
- Exit code 1: **DISABLED** (Run the stable thing)

### Configuration
Edit `self_improvement/rollout_config.json`:

```json
{
  "new_search_logic": {
    "enabled": true,
    "pct": 50,
    "whitelist": ["user:mike", "session:dev"],
    "blacklist": ["user:guest"]
  }
}
```

## How it works
1. **Config Check:** If feature is in config, check `enabled` flag.
2. **Whitelist/Blacklist:** Check if target is explicitly allowed/denied.
3. **Percentage Rollout:** Deterministically hash `feature + target` to get a value 0-100.
4. **Compare:** If value < `pct`, enable.

## Best Practice
- Always provide a fallback "stable" path in your code.
- Use `target` like `session_id` or `user_id` for consistency.
- Monitor logs for "Canary Success" vs "Stable Success".
