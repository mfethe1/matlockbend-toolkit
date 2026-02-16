# JiraFlow — 15m sprint (2026-02-12 13:45 ET)

## Goal
Fix GitHub Action robustness: prevent `JSON.parse('...')` from breaking when JiraFlow API returns JSON containing quotes/newlines.

## Change shipped
- Updated `.github/workflows/jiraflow-action.yml` to base64-encode the JiraFlow API JSON response before writing it to `$GITHUB_OUTPUT`.
- Decoded + parsed the base64 payload inside `actions/github-script` using `Buffer.from(..., 'base64')`.

This was applied to both:
- **Issue triage** job (`steps.triage`)
- **PR analysis** job (`steps.analyze`)

## Why it matters
GitHub Actions output values are fragile when they contain unescaped characters/newlines. This change eliminates a class of workflow failures and makes JiraFlow’s demo/CI integration more reliable.

## Tests
- Repo test suite already green (`make test-fast` passed earlier in session).
- No runtime tests for GitHub Actions executed locally.

## Commit
- `fix(actions): safely parse JiraFlow JSON results via base64` (commit: `2e9bee8`)
