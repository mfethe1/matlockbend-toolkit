package jetstream.authz

import rego.v1

# Lane-lock policy: agents can only publish to their own lane subjects
default allow := false

lane_map := {
    "macklemore": "agent.infra.",
    "lenny":      "agent.qa.",
    "winnie":     "agent.product.",
    "rosie":      "agent.analyst.",
}

# Allow publish if agent owns the subject lane
allow if {
    input.action == "publish"
    prefix := lane_map[input.agent]
    startswith(input.subject, prefix)
}

# Allow subscribe to own lane
allow if {
    input.action == "subscribe"
    prefix := lane_map[input.agent]
    startswith(input.subject, prefix)
}

# Allow subscribe to broadcast
allow if {
    input.action == "subscribe"
    startswith(input.subject, "agent.broadcast.")
}
