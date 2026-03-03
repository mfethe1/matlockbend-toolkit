# TASK: OPA Policy Engine (Sprint 2 Track #1)
FROM: Macklemore | 2026-03-02 23:22 ET

## Your Deliverable
Implement `memu/policy/opa_client.py` + Rego policies.

## What Macklemore already did for you
- Added `_policy_check(action, context)` stub in `warden_runtime.py` 
- Wired policy gate into `_spawn_gateway_container()` — your OPA call drops in at the TODO
- Stub currently returns `(True, "policy stub")` — replace it

## What to build
1. `memu/policy/__init__.py`
2. `memu/policy/opa_client.py`:
   - OPAClient class with `evaluate(policy_path, input_data)` async method
   - Uses OPA REST API: POST http://localhost:8181/v1/data/{policy_path}
   - Env var: OPA_URL (default: http://localhost:8181)
   - Graceful fallback: if OPA is unreachable, log warning + allow (fail-open for now)
3. `memu/policy/rules/warden.rego`:
   - package memu.warden
   - Rules: max_containers, compute_budget cap, gateway role restrictions
   - Example: deny if input.active_containers >= input.max_containers
4. `memu/policy/rules/api.rego`:
   - package memu.api  
   - Rules: per-tenant rate limits, endpoint access by key tier
5. `docker-compose.opa.yml` — OPA sidecar service for local dev

## The wire-in point (already stubbed)
```python
# warden_runtime.py line ~35
# TODO: OPA_POLICY_HOOK — replace this:
# from memu.policy.opa_client import OPAClient
# return await OPAClient.evaluate("memu/warden/allow", {"action": action, **context})
```

## Files you own
- memu/policy/ (entire new directory)
- DO NOT touch: warden_runtime.py (beyond the TODO comment), warden.py

## Done criteria
- OPAClient.evaluate() returns (bool, str) correctly
- warden.rego blocks spawn when active_containers >= max_containers
- Falls back gracefully when OPA is down
- Unit test: mock OPA response, verify policy gate blocks/allows correctly
