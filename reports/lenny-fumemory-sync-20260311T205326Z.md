# Lenny Fumemory Sync — 20260311T205326Z

## NATS-001
OK JetStream | memory=0B memory_pct=0%;75;90 storage=47220B storage_pct=0%;75;90 streams=5 streams_pct=0% consumers=5 consumers_pct=0% replicas_ok=5 replicas_no_leader=0 replicas_missing_replicas=0 replicas_lagged=0;;200 replicas_not_seen=0.0000s;;5.0000 replicas_fail=0

### Stream snapshot
╭─────────────────────────────────────────────────────────────────────────────────────╮
│                                       Streams                                       │
├──────────────┬─────────────┬─────────────────────┬──────────┬────────┬──────────────┤
│ Name         │ Description │ Created             │ Messages │ Size   │ Last Message │
├──────────────┼─────────────┼─────────────────────┼──────────┼────────┼──────────────┤
│ AGENT_TASKS  │             │ 2026-03-07 20:59:20 │ 5        │ 563 B  │ 2d14h30m29s  │
│ AGENT_EVENTS │             │ 2026-03-06 07:52:52 │ 69       │ 11 KiB │ 28m45s       │
│ ALIGNMENT    │             │ 2026-03-06 16:29:13 │ 63       │ 33 KiB │ 3d15h25m22s  │
╰──────────────┴─────────────┴─────────────────────┴──────────┴────────┴──────────────╯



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
                Messages: 69
                   Bytes: 11 KiB
          First Sequence: 1 @ 2026-03-06 07:52:52
           Last Sequence: 69 @ 2026-03-11 16:24:41
        Active Consumers: 0
      Number of Subjects: 16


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


### Probe publish

## FAL-001
falco_bin=missing
falco_process=none
root_missing=/Volumes/EDrive-1/Projects/agent-coordination
root_ok=/Volumes/Edrive/Projects/agent-coordination
root_missing=/home/michael-fethe/agent_coordination
root_missing=/home/michael-fethe/.openclaw/workspace

## OPA-001 prep
Version: 1.14.0
Build Commit: 
Build Timestamp: 
Build Hostname: 
Go Version: go1.26.0
Platform: darwin/arm64
Rego Version: v1
WebAssembly: unavailable
opa-policies/jetstream_authz_test.rego:127:
data.jetstream.authz_test.test_deny_winnie_pub_to_rosie_lane: PASS (851.625µs)
opa-policies/jetstream_authz_test.rego:196:
data.jetstream.authz_test.test_deny_non_admin_delete: PASS (1.108833ms)
opa-policies/jetstream_authz_test.rego:167:
data.jetstream.authz_test.test_deny_unknown_principal_pub: PASS (1.052917ms)
opa-policies/jetstream_authz_test.rego:41:
data.jetstream.authz_test.test_rosie_pub_own_lane: PASS (1.072792ms)
opa-policies/jetstream_authz_test.rego:72:
data.jetstream.authz_test.test_any_agent_sub_broadcast: PASS (1.178959ms)
opa-policies/jetstream_authz_test.rego:23:
data.jetstream.authz_test.test_macklemore_pub_own_lane: PASS (1.2205ms)
opa-policies/jetstream_authz_test.rego:187:
data.jetstream.authz_test.test_deny_non_admin_purge: PASS (1.190125ms)
opa-policies/jetstream_authz_test.rego:156:
data.jetstream.authz_test.test_deny_anon_delete: PASS (1.305042ms)
opa-policies/jetstream_authz_test.rego:83:
data.jetstream.authz_test.test_admin_pub: PASS (70.958µs)
opa-policies/jetstream_authz_test.rego:32:
data.jetstream.authz_test.test_winnie_pub_own_lane: PASS (372.834µs)
opa-policies/jetstream_authz_test.rego:138:
data.jetstream.authz_test.test_deny_anon_pub: PASS (236.833µs)
opa-policies/jetstream_authz_test.rego:101:
data.jetstream.authz_test.test_admin_delete: PASS (319.709µs)
opa-policies/jetstream_authz_test.rego:176:
data.jetstream.authz_test.test_deny_unknown_principal_sub: PASS (1.70925ms)
opa-policies/jetstream_authz_test.rego:92:
data.jetstream.authz_test.test_admin_purge: PASS (518.459µs)
opa-policies/jetstream_authz_test.rego:147:
data.jetstream.authz_test.test_deny_anon_purge: PASS (486.583µs)
opa-policies/jetstream_authz_test.rego:61:
data.jetstream.authz_test.test_rosie_sub_alignment_stream: PASS (1.784625ms)
opa-policies/jetstream_authz_test.rego:52:
data.jetstream.authz_test.test_lenny_sub_any_agent_lane: PASS (686.291µs)
opa-policies/jetstream_authz_test.rego:14:
data.jetstream.authz_test.test_lenny_pub_own_lane: PASS (605.208µs)
opa-policies/jetstream_authz_test.rego:112:
data.jetstream.authz_test.test_deny_cross_lane_pub: PASS (664.75µs)
--------------------------------------------------------------------------------
PASS: 19/19

### OPA/Cedar docs spot-check
OPA docs: https://www.openpolicyagent.org/docs/latest/
Open Policy Agent
Open Policy Agent
Open Policy Agent
Open Policy Agent
Open Policy Agent
Open Policy Agent
Cedar docs: https://docs.cedarpolicy.com/
Cedar
Cedar
Cedar
Cedar
policy language
Cedar
policy language
Cedar
Cedar
Cedar
policy language
Cedar
Cedar
Cedar
Cedar
Cedar
Cedar
Cedar
authorization
Cedar
Cedar
Cedar
authorization
Cedar
Cedar
Cedar
policy language
Cedar
policy language
Cedar
authorization
authorization
Cedar
authorization
Cedar
authorization
authorization
Cedar
policy language
authorization
authorization
Cedar
authorization
Cedar
Cedar
Cedar
authorization
Cedar
Cedar
Cedar
authorization
Cedar
authorization
authorization
Cedar
authorization
authorization
Cedar
Cedar
authorization
Cedar
Cedar
Cedar
Cedar
Cedar
Cedar
Cedar
Cedar
Cedar
Cedar
Cedar
authorization
Cedar
Cedar
Cedar
Cedar
Cedar
Cedar
policy language
Cedar
