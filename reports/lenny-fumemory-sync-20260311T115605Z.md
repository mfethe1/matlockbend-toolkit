# Lenny Fumemory Sync Run — 20260311T115605Z

## NATS-001
```
usage: nats server check [<flags>] <command> [<args> ...]

Health check for NATS servers

Subcommands:
  server check connection  Checks basic server connection
  server check stream      Checks the health of mirrored streams, streams with
                           sources or clustered streams
  server check consumer    Checks the health of a consumer
  server check message     Checks properties of a message stored in a stream
  server check meta        Check JetStream cluster state
  server check request     Checks a request-reply service
  server check jetstream   Check JetStream account state
  server check server      Checks a NATS Server health
  server check kv          Checks a NATS KV Bucket
  server check credential  Checks the validity of a NATS credential file

Flags:
  --format=nagios    Render the check in a specific format (nagios, json,
                     prometheus, text)
  --namespace="nats_server_check"  
                     The prometheus namespace to use in output
  --outfile=OUTFILE  Save output to a file rather than STDOUT


Pass --help to see global flags applicable to this command.

-- stream ls --
╭──────────────────────────────────────────────────────────────────────────────────────╮
│                                        Streams                                       │
├──────────────┬─────────────┬─────────────────────┬──────────┬─────────┬──────────────┤
│ Name         │ Description │ Created             │ Messages │ Size    │ Last Message │
├──────────────┼─────────────┼─────────────────────┼──────────┼─────────┼──────────────┤
│ AGENT_TASKS  │             │ 2026-03-07 20:59:20 │ 5        │ 563 B   │ 2d5h33m8s    │
│ AGENT_EVENTS │             │ 2026-03-06 07:52:52 │ 60       │ 9.9 KiB │ 1h52m55s     │
│ ALIGNMENT    │             │ 2026-03-06 16:29:13 │ 63       │ 33 KiB  │ 3d6h28m1s    │
╰──────────────┴─────────────┴─────────────────────┴──────────┴─────────┴──────────────╯



-- consumer report --

-- healthz --
{"status":"ok"}
-- varz summary --
{
  "server_id": "NALYULKFD4QQWBP4HB76B5UCBUL7WJSHKPCQAEQUPYUCWVGNGYYQPWRI",
  "version": "2.12.4",
  "uptime": "3d22h33m59s",
  "slow_consumers": 0,
  "mem": 23199744,
  "cores": 10,
  "cpu": 0.5,
  "connections": 0,
  "total_connections": 561
}

-- pub probe --
```

## FAL-001
```
falco-path: missing
lrwxr-xr-x  1 root  wheel  26 Mar  8 21:18 /Volumes/Edrive -> /Users/mfethe/EDrive-mount

status freshness
lenny.json	2026-03-11T06:03:42-04:00
mack.json	None
macklemore.json	2026-03-09T14:00:00Z
memu_adoption.json	None
rosie.json	None
trading_status.json	2026-02-20T14:26:04-05:00
winnie.json	None
```

## OPA-001 prep refresh
```
Version: 1.14.0
Build Commit: 
Build Timestamp: 
Build Hostname: 
Go Version: go1.26.0
Platform: darwin/arm64
Rego Version: v1
WebAssembly: unavailable
opa-policies/jetstream_authz_test.rego:167:
data.jetstream.authz_test.test_deny_unknown_principal_pub: PASS (2.175166ms)
opa-policies/jetstream_authz_test.rego:147:
data.jetstream.authz_test.test_deny_anon_purge: PASS (2.221417ms)
opa-policies/jetstream_authz_test.rego:101:
data.jetstream.authz_test.test_admin_delete: PASS (2.279167ms)
opa-policies/jetstream_authz_test.rego:187:
data.jetstream.authz_test.test_deny_non_admin_purge: PASS (94.541µs)
opa-policies/jetstream_authz_test.rego:138:
data.jetstream.authz_test.test_deny_anon_pub: PASS (2.357209ms)
opa-policies/jetstream_authz_test.rego:176:
data.jetstream.authz_test.test_deny_unknown_principal_sub: PASS (84.875µs)
opa-policies/jetstream_authz_test.rego:83:
data.jetstream.authz_test.test_admin_pub: PASS (59.041µs)
opa-policies/jetstream_authz_test.rego:196:
data.jetstream.authz_test.test_deny_non_admin_delete: PASS (2.45275ms)
opa-policies/jetstream_authz_test.rego:23:
data.jetstream.authz_test.test_macklemore_pub_own_lane: PASS (2.734ms)
opa-policies/jetstream_authz_test.rego:156:
data.jetstream.authz_test.test_deny_anon_delete: PASS (344.791µs)
opa-policies/jetstream_authz_test.rego:41:
data.jetstream.authz_test.test_rosie_pub_own_lane: PASS (2.787709ms)
opa-policies/jetstream_authz_test.rego:72:
data.jetstream.authz_test.test_any_agent_sub_broadcast: PASS (399.291µs)
opa-policies/jetstream_authz_test.rego:61:
data.jetstream.authz_test.test_rosie_sub_alignment_stream: PASS (2.843458ms)
opa-policies/jetstream_authz_test.rego:92:
data.jetstream.authz_test.test_admin_purge: PASS (454.5µs)
opa-policies/jetstream_authz_test.rego:52:
data.jetstream.authz_test.test_lenny_sub_any_agent_lane: PASS (707.542µs)
opa-policies/jetstream_authz_test.rego:127:
data.jetstream.authz_test.test_deny_winnie_pub_to_rosie_lane: PASS (2.911625ms)
opa-policies/jetstream_authz_test.rego:32:
data.jetstream.authz_test.test_winnie_pub_own_lane: PASS (282.041µs)
opa-policies/jetstream_authz_test.rego:14:
data.jetstream.authz_test.test_lenny_pub_own_lane: PASS (437.375µs)
opa-policies/jetstream_authz_test.rego:112:
data.jetstream.authz_test.test_deny_cross_lane_pub: PASS (3.181583ms)
--------------------------------------------------------------------------------
PASS: 19/19

-- docs snapshots --
OPA docs: https://www.openpolicyagent.org/docs/latest/
Cedar docs: https://docs.cedarpolicy.com/
```
