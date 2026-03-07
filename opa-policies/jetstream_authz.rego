package jetstream.authz

import rego.v1

# -------------------------------------------------------------------
# NATS JetStream Subject-Level Authorization Policy
# OPA-001 Implementation — merged canonical + fumemory/memu, 2026-03-07
# -------------------------------------------------------------------
# Input shape:
#   input.principal  — agent name (e.g. "lenny", "macklemore")
#   input.action     — "pub" | "sub" | "purge" | "delete"
#   input.subject    — NATS subject (e.g. "agent.lenny.health")
#   input.stream     — JetStream stream name (e.g. "AGENT_EVENTS")
# -------------------------------------------------------------------

# Known agents (hard-coded allowlist; extend as team grows)
valid_agents := {"lenny", "macklemore", "rosie", "winnie", "admin"}

# Lane map: agent name → subject prefix (for legacy compat)
lane_map := {
    "macklemore": "agent.infra.",
    "lenny":      "agent.qa.",
    "winnie":     "agent.product.",
    "rosie":      "agent.analyst.",
}

default allow := false
default deny  := false

# ALLOW: agent publishes to own lane
allow if {
    input.action == "pub"
    input.principal in valid_agents
    input.principal != "anonymous"
    subject_lane := split(input.subject, ".")[1]
    subject_lane == input.principal
}

# ALLOW: any valid agent may subscribe to any agent.* subject (read-only)
allow if {
    input.action == "sub"
    input.principal in valid_agents
    input.principal != "anonymous"
    startswith(input.subject, "agent.")
}

# ALLOW: any valid agent may subscribe to broadcast
allow if {
    input.action == "sub"
    input.principal in valid_agents
    startswith(input.subject, "agent.broadcast.")
}

# ALLOW: admin may publish, subscribe, purge, or delete on any subject
allow if {
    input.principal == "admin"
    input.action in {"pub", "sub", "purge", "delete"}
}

# DENY: cross-lane publish (principal trying to write to another agent's lane)
deny if {
    input.action == "pub"
    input.principal in valid_agents
    input.principal != "admin"
    subject_parts := split(input.subject, ".")
    count(subject_parts) >= 2
    subject_parts[1] != input.principal
}

# DENY: anonymous publish/purge/delete
deny if {
    input.action in {"pub", "purge", "delete"}
    input.principal == "anonymous"
}

# DENY: unknown principal
deny if {
    not input.principal in valid_agents
}

# DENY: purge or delete by non-admin
deny if {
    input.action in {"purge", "delete"}
    input.principal != "admin"
}
