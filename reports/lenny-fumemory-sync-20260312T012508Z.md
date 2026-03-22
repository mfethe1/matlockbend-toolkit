# Lenny Fumemory Sync 20260312T012508Z

## NATS-001
```
$ curl -sS http://127.0.0.1:8222/healthz
{"status":"ok"}
$ nats server check jetstream --json
usage: nats server check jetstream [<flags>]

Check JetStream account state

Multiple checks and thresholds can be passed in one command

# You should set both warn and critical thresholds where applicable

For most flags setting critical to a smaller value than warn will invert the
check from >= to <=

Flags:
  --mem-warn=75               Warning threshold for memory storage, in percent
                              of limit
  --mem-critical=90           Critical threshold for memory storage, in percent
                              of limit
  --store-warn=75             Warning threshold for disk storage, in percent of
                              limit
  --store-critical=90         Critical threshold for disk storage, in percent of
                              limit
  --streams-warn=-1           Warning threshold for number of streams used,
                              in percent of limit
  --streams-critical=-1       Critical threshold for number of streams used,
                              in percent of limit
  --consumers-warn=-1         Warning threshold for number of consumers used,
                              in percent of limit
  --consumers-critical=-1     Critical threshold for number of consumers used,
                              in percent of limit
  --[no-]replicas             Checks if all streams have healthy replicas
  --replica-seen-critical=5s  Critical threshold for when a stream replica
                              should have been seen, as a duration
  --replica-lag-critical=200  Critical threshold for how many operations behind
                              a peer can be

Command Aliases: js

Pass --help to see global flags applicable to this command.

$ nats stream ls --json
[
  "AGENT_EVENTS",
  "AGENT_TASKS",
  "ALIGNMENT"
]

$ nats consumer ls AGENT_EVENTS --json
null

$ nats consumer ls AGENT_TASKS --json
[
  "broadcast_tasks_consumer",
  "lenny_tasks_consumer"
]
```

## FAL-001
```
$ command -v falco && falco --version
falco-missing

missing /Volumes/EDrive-1/Projects/agent-coordination
present /Volumes/Edrive/Projects/agent-coordination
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
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:23:
data.jetstream.authz_test.test_macklemore_pub_own_lane: PASS (1.875208ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:176:
data.jetstream.authz_test.test_deny_unknown_principal_sub: PASS (1.872708ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:52:
data.jetstream.authz_test.test_lenny_sub_any_agent_lane: PASS (1.918083ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:41:
data.jetstream.authz_test.test_rosie_pub_own_lane: PASS (1.956208ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:196:
data.jetstream.authz_test.test_deny_non_admin_delete: PASS (110.792µs)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:147:
data.jetstream.authz_test.test_deny_anon_purge: PASS (84.667µs)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:72:
data.jetstream.authz_test.test_any_agent_sub_broadcast: PASS (115.792µs)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:61:
data.jetstream.authz_test.test_rosie_sub_alignment_stream: PASS (2.0225ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:187:
data.jetstream.authz_test.test_deny_non_admin_purge: PASS (2.027041ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:83:
data.jetstream.authz_test.test_admin_pub: PASS (1.989083ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:101:
data.jetstream.authz_test.test_admin_delete: PASS (295.042µs)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:127:
data.jetstream.authz_test.test_deny_winnie_pub_to_rosie_lane: PASS (2.342375ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:167:
data.jetstream.authz_test.test_deny_unknown_principal_pub: PASS (2.309375ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:92:
data.jetstream.authz_test.test_admin_purge: PASS (347.792µs)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:156:
data.jetstream.authz_test.test_deny_anon_delete: PASS (387.958µs)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:14:
data.jetstream.authz_test.test_lenny_pub_own_lane: PASS (2.463542ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:138:
data.jetstream.authz_test.test_deny_anon_pub: PASS (426.542µs)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:32:
data.jetstream.authz_test.test_winnie_pub_own_lane: PASS (526.542µs)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:112:
data.jetstream.authz_test.test_deny_cross_lane_pub: PASS (738.417µs)
--------------------------------------------------------------------------------
PASS: 19/19
```
