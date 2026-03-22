# Lenny Fumemory Sync — 2026-03-12 06:54 EDT

## Scope
- NATS-001 (Stabilize NATS JetStream)
- FAL-001 (Fallback/host audit)
- OPA-001 prep refresh (OPA/Cedar docs)

## Evidence

### NATS-001

```bash
$ nats server check jetstream --server nats://127.0.0.1:4222
OK JetStream | memory=0B memory_pct=0%;75;90 storage=47718B storage_pct=0%;75;90 streams=7 streams_pct=0% consumers=5 consumers_pct=0% replicas_ok=7 replicas_no_leader=0 replicas_missing_replicas=0 replicas_lagged=0;;200 replicas_not_seen=0.0000s;;5.0000 replicas_fail=0

$ curl -sf http://127.0.0.1:8222/healthz
{"status":"ok"}

$ nats stream info AGENT_EVENTS --server nats://127.0.0.1:4222
Information for Stream AGENT_EVENTS created 2026-03-06 07:52:52

                Subjects: agent.>
                Replicas: 1
                 Storage: File

Options:

               Retention: Limits
         Acknowledgments: true
          Discard Policy: Old
        Duplicate Window: 2m0s
              Direct Get: true
    Allows Batch Publish: false
         Allows Counters: false
       Allows Msg Delete: true
  Allows Per-Message TTL: false
            Allows Purge: true
        Allows Schedules: false
          Allows Rollups: false

Limits:

        Maximum Messages: 100,000
     Maximum Per Subject: unlimited
           Maximum Bytes: 512 MiB
             Maximum Age: 7d0h0m0s
    Maximum Message Size: 1.0 MiB
       Maximum Consumers: unlimited

State:

            Host Version: 2.12.4
      Required API Level: 0 hosted at level 2
                Messages: 75
                   Bytes: 11 KiB
          First Sequence: 1 @ 2026-03-06 07:52:52
           Last Sequence: 75 @ 2026-03-11 21:52:26
        Active Consumers: 0
      Number of Subjects: 16


$ nats stream info AGENT_TASKS --server nats://127.0.0.1:4222
Information for Stream AGENT_TASKS created 2026-03-07 20:59:20

                Subjects: tasks.>
                Replicas: 1
                 Storage: File

Options:

               Retention: Limits
         Acknowledgments: true
          Discard Policy: Old
        Duplicate Window: 2m0s
              Direct Get: true
    Allows Batch Publish: false
         Allows Counters: false
       Allows Msg Delete: true
  Allows Per-Message TTL: false
            Allows Purge: true
        Allows Schedules: false
          Allows Rollups: false

Limits:

        Maximum Messages: 1,000
     Maximum Per Subject: unlimited
           Maximum Bytes: 10 MiB
             Maximum Age: 7d0h0m0s
    Maximum Message Size: 64 KiB
       Maximum Consumers: unlimited

State:

            Host Version: 2.12.4
      Required API Level: 0 hosted at level 2
                Messages: 5
                   Bytes: 563 B
          First Sequence: 1 @ 2026-03-07 21:00:09
           Last Sequence: 5 @ 2026-03-09 02:22:57
        Active Consumers: 2
      Number of Subjects: 3


$ nats stream info ALIGNMENT --server nats://127.0.0.1:4222
Information for Stream ALIGNMENT created 2026-03-07 08:22:04

                Subjects: swarm.alignment.>
                Replicas: 1
                 Storage: File

Options:

               Retention: Limits
         Acknowledgments: true
          Discard Policy: Old
        Duplicate Window: 2m0s
    Allows Batch Publish: false
         Allows Counters: false
       Allows Msg Delete: true
  Allows Per-Message TTL: false
            Allows Purge: true
        Allows Schedules: false
          Allows Rollups: false

Limits:

        Maximum Messages: unlimited
     Maximum Per Subject: unlimited
           Maximum Bytes: unlimited
             Maximum Age: unlimited
    Maximum Message Size: unlimited
       Maximum Consumers: unlimited

State:

            Host Version: 2.12.4
      Required API Level: 0 hosted at level 2
                Messages: 63
                   Bytes: 33 KiB
          First Sequence: 1 @ 2026-03-06 16:29:13
           Last Sequence: 63 @ 2026-03-08 00:28:04
        Active Consumers: 3
      Number of Subjects: 7

```

### FAL-001

```bash
$ command -v falco || echo falco-missing
falco-missing

$ pgrep -fl falco || echo falco-process-missing
falco-process-missing

$ [ -d /Volumes/EDrive-1/Projects/agent-coordination ] && echo available || echo missing
missing
$ [ -d /Volumes/Edrive/Projects/agent-coordination ] && echo available || echo missing
missing
$ [ -d /home/michael-fethe/agent_coordination ] && echo available || echo missing
missing
$ [ -d /home/michael-fethe/.openclaw/workspace ] && echo available || echo missing
missing
```

### OPA-001 prep

```bash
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
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:196:
data.jetstream.authz_test.test_deny_non_admin_delete: PASS (2.369792ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:101:
data.jetstream.authz_test.test_admin_delete: PASS (2.337666ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:83:
data.jetstream.authz_test.test_admin_pub: PASS (2.388084ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:92:
data.jetstream.authz_test.test_admin_purge: PASS (2.402709ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:156:
data.jetstream.authz_test.test_deny_anon_delete: PASS (120.584µs)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:138:
data.jetstream.authz_test.test_deny_anon_pub: PASS (90.875µs)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:147:
data.jetstream.authz_test.test_deny_anon_purge: PASS (70.958µs)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:176:
data.jetstream.authz_test.test_deny_unknown_principal_sub: PASS (67.666µs)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:52:
data.jetstream.authz_test.test_lenny_sub_any_agent_lane: PASS (2.751708ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:14:
data.jetstream.authz_test.test_lenny_pub_own_lane: PASS (2.75775ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:127:
data.jetstream.authz_test.test_deny_winnie_pub_to_rosie_lane: PASS (377.833µs)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:72:
data.jetstream.authz_test.test_any_agent_sub_broadcast: PASS (458.208µs)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:32:
data.jetstream.authz_test.test_winnie_pub_own_lane: PASS (2.826125ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:167:
data.jetstream.authz_test.test_deny_unknown_principal_pub: PASS (97.292µs)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:187:
data.jetstream.authz_test.test_deny_non_admin_purge: PASS (90.208µs)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:23:
data.jetstream.authz_test.test_macklemore_pub_own_lane: PASS (3.013708ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:112:
data.jetstream.authz_test.test_deny_cross_lane_pub: PASS (719.167µs)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:61:
data.jetstream.authz_test.test_rosie_sub_alignment_stream: PASS (3.292167ms)
/Users/mfethe/openclaw-shared/workspace/opa-policies/jetstream_authz_test.rego:41:
data.jetstream.authz_test.test_rosie_pub_own_lane: PASS (3.317792ms)
--------------------------------------------------------------------------------
PASS: 19/19

$ curl -s -o /dev/null -w '%{http_code} %{url_effective}' https://www.openpolicyagent.org/docs/latest/
301 https://www.openpolicyagent.org/docs/latest/
$ curl -s -o /dev/null -w '%{http_code} %{url_effective}' https://www.openpolicyagent.org/docs/latest/rest-api
301 https://www.openpolicyagent.org/docs/latest/rest-api
$ curl -s -o /dev/null -w '%{http_code} %{url_effective}' https://docs.cedarpolicy.com/
200 https://docs.cedarpolicy.com/
$ curl -s -o /dev/null -w '%{http_code} %{url_effective}' https://docs.cedarpolicy.com/policies/syntax-policy.html
200 https://docs.cedarpolicy.com/policies/syntax-policy.html
```
