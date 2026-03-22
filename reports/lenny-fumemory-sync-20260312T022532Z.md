# Lenny Fumemory Sync 20260312T022532Z

## NATS-001
```
$ curl -sS http://127.0.0.1:8222/healthz

$ nats stream ls --json

$ nats stream info AGENT_EVENTS --json

$ nats consumer ls AGENT_EVENTS --json

$ nats consumer ls AGENT_TASKS --json
```

## FAL-001
```
$ command -v falco && falco --version
falco-missing

missing /Volumes/EDrive-1/Projects/agent-coordination
missing /Volumes/Edrive/Projects/agent-coordination
missing /home/michael-fethe/agent_coordination
missing /home/michael-fethe/.openclaw/workspace
```

## OPA-001 prep (OPA/Cedar docs refresh)
```
$ opa version
Version: 1.14.0
Build Commit: 
Build Timestamp: 
Build Hostname: 
Go Version: go1.26.0
Platform: darwin/arm64
Rego Version: v1
WebAssembly: unavailable

$ opa test /Users/mfethe/openclaw-shared/workspace/opa-policies -v
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:83:
data.jetstream.authz_test.test_admin_pub: PASS (2.397625ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:138:
data.jetstream.authz_test.test_deny_anon_pub: PASS (2.486959ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:147:
data.jetstream.authz_test.test_deny_anon_purge: PASS (2.488708ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:101:
data.jetstream.authz_test.test_admin_delete: PASS (2.496334ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:61:
data.jetstream.authz_test.test_rosie_sub_alignment_stream: PASS (2.824709ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:127:
data.jetstream.authz_test.test_deny_winnie_pub_to_rosie_lane: PASS (2.901584ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:23:
data.jetstream.authz_test.test_macklemore_pub_own_lane: PASS (2.988458ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:72:
data.jetstream.authz_test.test_any_agent_sub_broadcast: PASS (3.088791ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:196:
data.jetstream.authz_test.test_deny_non_admin_delete: PASS (3.206625ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:156:
data.jetstream.authz_test.test_deny_anon_delete: PASS (302.417µs)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:167:
data.jetstream.authz_test.test_deny_unknown_principal_pub: PASS (300.833µs)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:176:
data.jetstream.authz_test.test_deny_unknown_principal_sub: PASS (735.708µs)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:32:
data.jetstream.authz_test.test_winnie_pub_own_lane: PASS (1.456333ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:187:
data.jetstream.authz_test.test_deny_non_admin_purge: PASS (837.167µs)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:112:
data.jetstream.authz_test.test_deny_cross_lane_pub: PASS (3.991042ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:41:
data.jetstream.authz_test.test_rosie_pub_own_lane: PASS (1.525041ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:92:
data.jetstream.authz_test.test_admin_purge: PASS (1.470834ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:52:
data.jetstream.authz_test.test_lenny_sub_any_agent_lane: PASS (1.508583ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:14:
data.jetstream.authz_test.test_lenny_pub_own_lane: PASS (847.375µs)
--------------------------------------------------------------------------------
PASS: 19/19
```
