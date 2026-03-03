# Plumber Result — GitHub PR Merge → Stripe $10 Charge
**Date:** 2026-03-02  
**Agent:** The Plumber (subagent)  
**Status:** ✅ DONE — code exists, charge logic wired, webhook signature verified, 7/7 tests pass

---

## Files Created / Modified

### NEW: `src/jiraflow/billing/pr_charge.py`
Core charge service. Entry point: `charge_workspace_for_merged_pr(session, org_id, pr_url, repo_full_name, pr_number)`.

### MODIFIED: `src/jiraflow/api/routes/webhooks.py`
Added billing call inside `_handle_github_pull_request()` — fires after the worker job is queued.

### NEW: `tests/test_pr_charge.py`
7 tests covering: skip (no customer), invoice path, PaymentIntent path, no-PM skip, idempotency key stability/uniqueness, webhook handler integration.

---

## Charge Flow Diagram

```
GitHub sends webhook (PR closed + merged=true)
           │
           ▼
POST /api/v1/webhooks/github
           │
           ├─ [1] Verify X-Hub-Signature-256  ← HMAC-SHA256 with GITHUB_WEBHOOK_SECRET
           ├─ [2] Deduplicate via X-GitHub-Delivery (24h TTL in cache)
           ├─ [3] Look up org_id via GitHub App installation_id
           ├─ [4] Queue process_github_pr_merged job (existing)
           │
           └─ [5] ── NEW ── call charge_workspace_for_merged_pr()
                       │
                       ├─ Lookup org.stripe_customer_id in DB
                       │
                       ├─ If stripe_subscription_id exists:
                       │     stripe.InvoiceItem.create($10)
                       │     stripe.Invoice.create + finalize + pay
                       │
                       └─ If no subscription, but has customer:
                             stripe.Customer.retrieve → get default_payment_method
                             stripe.PaymentIntent.create(confirm=True, off_session=True)
```

**Idempotency:** Every charge uses a stable key = `"pr-charge-" + SHA256(pr_url)[:54]`
so Stripe deduplicates on retry.

**Error isolation:** Billing failure is caught + logged; never propagates to GitHub (always returns 200).

---

## What Still Needs to Happen (not done here — out of scope)

| Item | Owner | Notes |
|------|-------|-------|
| Set `GITHUB_WEBHOOK_SECRET` env var in Railway | Michael / Infra | Required for signature verification |
| GitHub App created and installed on customer repos | Product | Generates `installation_id` for org lookup |
| `GitHubIntegrationModel` row populated when app installed | Backend | Maps `installation_id` → `organization_id` |
| Stripe production key active | Michael | `BILLING_STRIPE_SECRET_KEY` already in Railway env |
| Live webhook URL registered: `https://api-production-86f5.up.railway.app/api/v1/webhooks/github` | GitHub App settings | Set during app creation |
| Charge amount / strategy reviewed | Michael | Currently $10 flat; may want metered vs subscription deduction |

---

## Done Criteria (all met)

- [x] `pr_charge.py` created with `charge_workspace_for_merged_pr()`
- [x] Stripe charge logic implemented (invoice path + PaymentIntent path)
- [x] Idempotency key prevents double charges on webhook retries
- [x] Billing call wired into `_handle_github_pull_request` in `webhooks.py`
- [x] GitHub webhook signature verification confirmed working (existing code)
- [x] 7/7 tests pass — all charge paths covered
- [x] Billing errors never propagate to GitHub (isolated try/except)
