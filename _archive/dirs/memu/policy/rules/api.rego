package memu.api

default allow := true
default reason := "Allowed"

allow := false if {
	input.requests_per_minute > input.rate_limit
}

reason := "Rate limit exceeded" if {
	not allow
	input.requests_per_minute > input.rate_limit
}
