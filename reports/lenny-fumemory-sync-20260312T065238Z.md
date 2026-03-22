# Lenny Fumemory Sync Evidence — 20260312T065238Z

## Scope
- NATS-001 (Stabilize NATS JetStream)
- FAL-001 (Fallback state audit)
- OPA-001 prep (OPA/Cedar docs refresh + policy verification)

## NATS-001
```
OK JetStream | memory=0B memory_pct=0%;75;90 storage=47718B storage_pct=0%;75;90 streams=7 streams_pct=0% consumers=5 consumers_pct=0% replicas_ok=7 replicas_no_leader=0 replicas_missing_replicas=0 replicas_lagged=0;;200 replicas_not_seen=0.0000s;;5.0000 replicas_fail=0
---
{"status":"ok"}
--- stream audit ---
Obtaining Stream stats

╭───────────────────────────────────────────────────────────────────────────────────────────────────────────────────╮
│                                                   Stream Report                                                   │
├────────────────────┬─────────┬───────────┬───────────┬──────────┬─────────┬──────┬─────────┬───────────┬──────────┤
│ Stream             │ Storage │ Placement │ Consumers │ Messages │ Bytes   │ Lost │ Deleted │ API Level │ Replicas │
├────────────────────┼─────────┼───────────┼───────────┼──────────┼─────────┼──────┼─────────┼───────────┼──────────┤
│ KV_GATEWAY_STATE   │ File    │           │ 0         │ 0        │ 0 B     │ 0    │ 0       │ 1         │          │
│ KV_GLOBAL_SETTINGS │ File    │           │ 0         │ 0        │ 0 B     │ 0    │ 0       │ 1         │          │
│ KV_RESOURCE_LANES  │ File    │           │ 0         │ 0        │ 0 B     │ 0    │ 0       │ 1         │          │
│ AGENT_TASKS        │ File    │           │ 2         │ 5        │ 563 B   │ 0    │ 0       │ 0         │          │
│ KV_FENCING_TOKENS  │ File    │           │ 0         │ 13       │ 1.7 KiB │ 0    │ 24      │ 1         │          │
│ AGENT_EVENTS       │ File    │           │ 0         │ 75       │ 11 KiB  │ 0    │ 0       │ 0         │          │
│ ALIGNMENT          │ File    │           │ 3         │ 63       │ 33 KiB  │ 0    │ 0       │ 0         │          │
╰────────────────────┴─────────┴───────────┴───────────┴──────────┴─────────┴──────┴─────────┴───────────┴──────────╯

```

## FAL-001
```
falco: missing
/Volumes/EDrive-1/Projects/agent-coordination => missing
/Volumes/Edrive/Projects/agent-coordination => missing
/home/michael-fethe/agent_coordination => missing
/home/michael-fethe/.openclaw/workspace => missing
```

## OPA-001 prep
```
Version: 1.14.0
Build Commit: 
Build Timestamp: 
Build Hostname: 
Go Version: go1.26.0
Platform: darwin/arm64
Rego Version: v1
WebAssembly: unavailable
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:138:
data.jetstream.authz_test.test_deny_anon_pub: PASS (856.958µs)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:41:
data.jetstream.authz_test.test_rosie_pub_own_lane: PASS (1.054167ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:83:
data.jetstream.authz_test.test_admin_pub: PASS (117µs)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:61:
data.jetstream.authz_test.test_rosie_sub_alignment_stream: PASS (232.084µs)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:147:
data.jetstream.authz_test.test_deny_anon_purge: PASS (642.708µs)
--------------------------------------------------------------------------------
PASS: 19/19
cedar: missing
https://openpolicyagent.org/docs/latest/ => HTTP 301
https://www.openpolicyagent.org/docs/latest/rest-api => HTTP 301
https://docs.cedarpolicy.com/ => HTTP 200
https://docs.cedarpolicy.com/policies/syntax-policy.html => HTTP 200
```
