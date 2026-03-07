package jetstream.authz_test

import rego.v1
import data.jetstream.authz

# -------------------------------------------------------------------
# OPA-001 Test Suite — jetstream_authz.rego
# Author: lenny | Created: 2026-03-07
# Run: opa test opa-policies/ -v
# -------------------------------------------------------------------

# ── ALLOW: own-lane publish ──────────────────────────────────────────

test_lenny_pub_own_lane if {
    authz.allow with input as {
        "principal": "lenny",
        "action":    "pub",
        "subject":   "agent.lenny.health",
        "stream":    "AGENT_EVENTS",
    }
}

test_macklemore_pub_own_lane if {
    authz.allow with input as {
        "principal": "macklemore",
        "action":    "pub",
        "subject":   "agent.macklemore.deploy",
        "stream":    "AGENT_EVENTS",
    }
}

test_winnie_pub_own_lane if {
    authz.allow with input as {
        "principal": "winnie",
        "action":    "pub",
        "subject":   "agent.winnie.revenue",
        "stream":    "AGENT_EVENTS",
    }
}

test_rosie_pub_own_lane if {
    authz.allow with input as {
        "principal": "rosie",
        "action":    "pub",
        "subject":   "agent.rosie.analysis",
        "stream":    "AGENT_EVENTS",
    }
}

# ── ALLOW: valid agent subscribes to agent.* ─────────────────────────

test_lenny_sub_any_agent_lane if {
    authz.allow with input as {
        "principal": "lenny",
        "action":    "sub",
        "subject":   "agent.macklemore.status",
        "stream":    "AGENT_EVENTS",
    }
}

test_rosie_sub_alignment_stream if {
    authz.allow with input as {
        "principal": "rosie",
        "action":    "sub",
        "subject":   "agent.lenny.health",
        "stream":    "ALIGNMENT",
    }
}

# ── ALLOW: broadcast subscribe ────────────────────────────────────────

test_any_agent_sub_broadcast if {
    authz.allow with input as {
        "principal": "winnie",
        "action":    "sub",
        "subject":   "agent.broadcast.alerts",
        "stream":    "AGENT_EVENTS",
    }
}

# ── ALLOW: admin full access ──────────────────────────────────────────

test_admin_pub if {
    authz.allow with input as {
        "principal": "admin",
        "action":    "pub",
        "subject":   "agent.lenny.health",
        "stream":    "AGENT_EVENTS",
    }
}

test_admin_purge if {
    authz.allow with input as {
        "principal": "admin",
        "action":    "purge",
        "subject":   "agent.lenny.health",
        "stream":    "AGENT_EVENTS",
    }
}

test_admin_delete if {
    authz.allow with input as {
        "principal": "admin",
        "action":    "delete",
        "subject":   "agent.macklemore.deploy",
        "stream":    "AGENT_EVENTS",
    }
}

# ── DENY: cross-lane publish ──────────────────────────────────────────

test_deny_cross_lane_pub if {
    not authz.allow with input as {
        "principal": "lenny",
        "action":    "pub",
        "subject":   "agent.macklemore.deploy",
        "stream":    "AGENT_EVENTS",
    }
    authz.deny with input as {
        "principal": "lenny",
        "action":    "pub",
        "subject":   "agent.macklemore.deploy",
        "stream":    "AGENT_EVENTS",
    }
}

test_deny_winnie_pub_to_rosie_lane if {
    not authz.allow with input as {
        "principal": "winnie",
        "action":    "pub",
        "subject":   "agent.rosie.analysis",
        "stream":    "AGENT_EVENTS",
    }
}

# ── DENY: anonymous actions ───────────────────────────────────────────

test_deny_anon_pub if {
    authz.deny with input as {
        "principal": "anonymous",
        "action":    "pub",
        "subject":   "agent.lenny.health",
        "stream":    "AGENT_EVENTS",
    }
}

test_deny_anon_purge if {
    authz.deny with input as {
        "principal": "anonymous",
        "action":    "purge",
        "subject":   "agent.lenny.health",
        "stream":    "AGENT_EVENTS",
    }
}

test_deny_anon_delete if {
    authz.deny with input as {
        "principal": "anonymous",
        "action":    "delete",
        "subject":   "agent.lenny.health",
        "stream":    "AGENT_EVENTS",
    }
}

# ── DENY: unknown principal ───────────────────────────────────────────

test_deny_unknown_principal_pub if {
    authz.deny with input as {
        "principal": "rogue_agent",
        "action":    "pub",
        "subject":   "agent.lenny.health",
        "stream":    "AGENT_EVENTS",
    }
}

test_deny_unknown_principal_sub if {
    authz.deny with input as {
        "principal": "unknown",
        "action":    "sub",
        "subject":   "agent.lenny.health",
        "stream":    "AGENT_EVENTS",
    }
}

# ── DENY: non-admin purge / delete ────────────────────────────────────

test_deny_non_admin_purge if {
    authz.deny with input as {
        "principal": "lenny",
        "action":    "purge",
        "subject":   "agent.lenny.health",
        "stream":    "AGENT_EVENTS",
    }
}

test_deny_non_admin_delete if {
    authz.deny with input as {
        "principal": "macklemore",
        "action":    "delete",
        "subject":   "agent.macklemore.deploy",
        "stream":    "AGENT_EVENTS",
    }
}
