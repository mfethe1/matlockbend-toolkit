package memu.warden

default allow := false
default reason := "Default deny"

allow if {
	input.action == "spawn"
	input.active_containers < input.max_containers
}

reason := "Container limit reached" if {
	not allow
	input.active_containers >= input.max_containers
}
