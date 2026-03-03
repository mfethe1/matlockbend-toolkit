package memu.api

default allow = true
default reason = "Allowed"

allow = false {
    input.requests_per_minute > input.rate_limit
}

reason = "Rate limit exceeded" {
    not allow
    input.requests_per_minute > input.rate_limit
}
