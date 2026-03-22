# Lenny Fumemory Sync Evidence — 2026-03-12T05:52:41Z

## NATS-001
- nats CLI present
- nats server not reachable; attempting restart
- nats server still unreachable
- healthz: {"status":"ok"}
- jetstream check:
    OK JetStream | memory=0B memory_pct=0%;75;90 storage=47718B storage_pct=0%;75;90 streams=7 streams_pct=0% consumers=5 consumers_pct=0% replicas_ok=7 replicas_no_leader=0 replicas_missing_replicas=0 replicas_lagged=0;;200 replicas_not_seen=0.0000s;;5.0000 replicas_fail=0
- stream audit:
  - AGENT_EVENTS
              Maximum Messages: 100,000
                      Messages: 75
                First Sequence: 1 @ 2026-03-06 07:52:52
                 Last Sequence: 75 @ 2026-03-11 21:52:26
              Active Consumers: 0
  - AGENT_TASKS
              Maximum Messages: 1,000
                      Messages: 5
                First Sequence: 1 @ 2026-03-07 21:00:09
                 Last Sequence: 5 @ 2026-03-09 02:22:57
              Active Consumers: 2
  - ALIGNMENT
              Maximum Messages: unlimited
                      Messages: 63
                First Sequence: 1 @ 2026-03-06 16:29:13
                 Last Sequence: 63 @ 2026-03-08 00:28:04
              Active Consumers: 3

## FAL-001
- falco binary missing
- falco process missing

## OPA-001 prep
- opa version: Version: 1.14.0
- opa tests:
    /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:187:
    data.jetstream.authz_test.test_deny_non_admin_purge: PASS (535.958µs)
    /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:14:
    data.jetstream.authz_test.test_lenny_pub_own_lane: PASS (567.417µs)
    /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:23:
    data.jetstream.authz_test.test_macklemore_pub_own_lane: PASS (457.625µs)
    /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:167:
    data.jetstream.authz_test.test_deny_unknown_principal_pub: PASS (505.833µs)
    /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:32:
    data.jetstream.authz_test.test_winnie_pub_own_lane: PASS (773.833µs)
    /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:72:
    data.jetstream.authz_test.test_any_agent_sub_broadcast: PASS (397.583µs)
    /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:138:
    data.jetstream.authz_test.test_deny_anon_pub: PASS (193.458µs)
    /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:92:
    data.jetstream.authz_test.test_admin_purge: PASS (71.833µs)
    /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:83:
    data.jetstream.authz_test.test_admin_pub: PASS (66.292µs)
    /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:127:
    data.jetstream.authz_test.test_deny_winnie_pub_to_rosie_lane: PASS (128.917µs)
    /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:156:
    data.jetstream.authz_test.test_deny_anon_delete: PASS (983.375µs)
    /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:52:
    data.jetstream.authz_test.test_lenny_sub_any_agent_lane: PASS (427.291µs)
    /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:147:
    data.jetstream.authz_test.test_deny_anon_purge: PASS (66.334µs)
    /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:101:
    data.jetstream.authz_test.test_admin_delete: PASS (68.25µs)
    /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:61:
    data.jetstream.authz_test.test_rosie_sub_alignment_stream: PASS (507.333µs)
    /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:196:
    data.jetstream.authz_test.test_deny_non_admin_delete: PASS (1.157042ms)
    /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:41:
    data.jetstream.authz_test.test_rosie_pub_own_lane: PASS (1.166458ms)
    /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:176:
    data.jetstream.authz_test.test_deny_unknown_principal_sub: PASS (794.458µs)
    /Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:112:
    data.jetstream.authz_test.test_deny_cross_lane_pub: PASS (1.263917ms)
    --------------------------------------------------------------------------------
    PASS: 19/19
- cedar CLI missing
- docs checks:
  - https://www.openpolicyagent.org/docs/latest/ => HTTP 200
  - https://www.openpolicyagent.org/docs/latest/rest-api => HTTP 200
  - https://docs.cedarpolicy.com/ => HTTP 200
  - https://docs.cedarpolicy.com/policies/syntax-policy.html => HTTP 200
