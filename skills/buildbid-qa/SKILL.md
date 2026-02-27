# BuildBid QA Skill

Systematic testing and validation for the BuildBid (bidcraft) construction estimation platform.

## Overview

This skill provides a methodical process for verifying that the BuildBid application is functional, visually consistent (bespoke dark theme), and that all new features (3D, Voice, Agent) are working as intended.

## Capabilities

1.  **Full Test Suite:** Runs all Vitest and Playwright tests.
2.  **Visual Audit:** Verifies the "Bespoke Dark Slate" theme via browser snapshots.
3.  **Auth Verification:** Checks the Supabase sign-in flow and middleware protection.
4.  **Feature Check:** Validates 3D viewer rendering and Voice estimation API availability.
5.  **Environment Check:** Ensures all critical API keys (Anthropic, Supabase, Stripe) are present and valid.

## Usage

### Run Full QA Audit
`openclaw buildbid-qa audit`

### Verify Deployed Site
`openclaw buildbid-qa verify-remote --url https://buildbid.app`

### Run Specific Test Groups
- `openclaw buildbid-qa test --group auth`
- `openclaw buildbid-qa test --group vision`
- `openclaw buildbid-qa test --group agent`

## Requirements

- Node.js / npm
- Playwright
- Supabase CLI (optional, for local DB tests)

## Automation Sequence

When performing an audit, the agent should:
1.  Check git status and branch.
2.  Run `npm run test:unit` to ensure logic is sound.
3.  Run `npm run test:e2e` (Playwright) for functional UI testing.
4.  Use the `browser` tool to visit `https://buildbid.app` (or localhost) and:
    *   Verify `<html>` has `class="dark"`.
    *   Verify body has `bg-slate-950`.
    *   Verify "Sign In" button is visible and routes to `/login`.
    *   Verify "Start Estimate" button is present.
5.  Report a summary of PASS/FAIL with specific error logs for failures.
