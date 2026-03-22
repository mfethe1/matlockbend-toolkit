# Lenny Fumemory Sync 20260312T073348Z

## NATS-001
- Check if /Volumes/Edrive exists. If not, use local paths.
- nats-server process: RUNNING
  - 16557 nats-server -c /Users/mfethe/.nats/nats-jetstream.conf
- healthz:
  {"status":"ok"}- jetstream server check:
  OK JetStream | memory=0B memory_pct=0%;75;90 storage=47718B storage_pct=0%;75;90 streams=7 streams_pct=0% consumers=5 consumers_pct=0% replicas_ok=7 replicas_no_leader=0 replicas_missing_replicas=0 replicas_lagged=0;;200 replicas_not_seen=0.0000s;;5.0000 replicas_fail=0
- stream snapshot:
  [
    "AGENT_EVENTS",
    "AGENT_TASKS",
    "ALIGNMENT"
  ]

## FAL-001
- falco binary:
  falco-missing
- falco process:
  falco-not-running
- coordination roots availability:
  - DOWN: /Volumes/EDrive-1/Projects/agent-coordination
  - DOWN: /Volumes/Edrive/Projects/agent-coordination
  - DOWN: /home/michael-fethe/agent_coordination
  - DOWN: /home/michael-fethe/.openclaw/workspace
  - UP: /Users/mfethe/openclaw-shared/workspace/agent-coordination

## OPA-001 prep
- opa version:
  Version: 1.14.0
  Build Commit: 
  Build Timestamp: 
  Build Hostname: 
  Go Version: go1.26.0
  Platform: darwin/arm64
  Rego Version: v1
  WebAssembly: unavailable
- policy tests:
  /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:156:
  data.jetstream.authz_test.test_deny_anon_delete: PASS (137.791µs)
  /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:83:
  data.jetstream.authz_test.test_admin_pub: PASS (142.125µs)
  /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:52:
  data.jetstream.authz_test.test_lenny_sub_any_agent_lane: PASS (610.125µs)
  /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:138:
  data.jetstream.authz_test.test_deny_anon_pub: PASS (564.75µs)
  /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:32:
  data.jetstream.authz_test.test_winnie_pub_own_lane: PASS (1.006875ms)
  /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:127:
  data.jetstream.authz_test.test_deny_winnie_pub_to_rosie_lane: PASS (970.167µs)
  /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:14:
  data.jetstream.authz_test.test_lenny_pub_own_lane: PASS (1.031041ms)
  /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:167:
  data.jetstream.authz_test.test_deny_unknown_principal_pub: PASS (106.375µs)
  /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:176:
  data.jetstream.authz_test.test_deny_unknown_principal_sub: PASS (604.834µs)
  /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:92:
  data.jetstream.authz_test.test_admin_purge: PASS (68.75µs)
  /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:187:
  data.jetstream.authz_test.test_deny_non_admin_purge: PASS (85.084µs)
  /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:23:
  data.jetstream.authz_test.test_macklemore_pub_own_lane: PASS (1.12775ms)
  /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:61:
  data.jetstream.authz_test.test_rosie_sub_alignment_stream: PASS (105.542µs)
  /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:101:
  data.jetstream.authz_test.test_admin_delete: PASS (135.417µs)
  /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:147:
  data.jetstream.authz_test.test_deny_anon_purge: PASS (1.087ms)
  /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:196:
  data.jetstream.authz_test.test_deny_non_admin_delete: PASS (1.336875ms)
  /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:72:
  data.jetstream.authz_test.test_any_agent_sub_broadcast: PASS (290.25µs)
  /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:41:
  data.jetstream.authz_test.test_rosie_pub_own_lane: PASS (1.2535ms)
  /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:112:
  data.jetstream.authz_test.test_deny_cross_lane_pub: PASS (409.167µs)
  --------------------------------------------------------------------------------
  PASS: 19/19
