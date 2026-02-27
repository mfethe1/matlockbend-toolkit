# Link Validator Skill

QA gate for verifying URLs before they are shared with users.

## Overview

This skill ensures that any URL being sent in a message or used in a deployment is actually live, returns a 200 status code, and contains the expected content.

## Capabilities

1.  **Status Check:** Verifies HTTP status code (200 OK).
2.  **Content Verification:** Checks for specific strings or elements (e.g., ensuring the title is correct).
3.  **Broken Link Scanning:** Scans the target page for broken internal links.
4.  **Auto-Block:** If used in a pipeline, it can block the "Send" action if verification fails.

## Usage

### Simple Status Check
`openclaw link-validator check --url https://buildbid.app`

### Verify Page Content
`openclaw link-validator verify --url https://buildbid.app --expect "BuildBid"`

### Pre-Deployment Sweep
`openclaw link-validator sweep --url https://buildbid.app/dashboard --deep`

## Requirements

- `web_fetch` (for status/headers)
- `browser` (for full DOM/JavaScript rendering checks)

## Automation Protocol

Before an agent sends a URL to a user:
1.  Run `link-validator check`.
2.  If it returns 404, 500, or a timeout:
    *   **Do not send the link.**
    *   Log the failure in the session.
    *   Alert the user/team that the destination is unreachable.
3.  If it returns 200, proceed with the send.
