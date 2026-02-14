# Growth Strategy: JiraFlow
**Version:** 1.0.0
**Date:** 2026-02-13
**Framework:** Chief Growth Officer (CGO)

## 1. North Star Metric (NSM)
**Metric:** **Weekly Active Organizations (WAO)**

**Definition:**
The count of distinct Organizations that have successfully completed at least **one (1) automated sync event** (Jira↔GitHub) in the trailing 7 days.

**Why this metric?**
- **Value Alignment:** JiraFlow provides value only when it *syncs* data. An idle installation is a churn risk.
- **Revenue Correlation:** We bill per organization. An active organization is a retained customer.
- **Focus:** It forces us to solve for *activation* (getting the first sync) and *retention* (keeping them syncing).

---

## 2. Growth Model (AARRR)

### Acquisition (How they find us)
- **Primary Loop:** Cold Outreach (Email -> Demo -> Install).
- **Secondary Loop:** Marketplace Listing (Atlassian/GitHub).
- **Metric:** New Qualified Leads / Site Visitors.

### Activation (The "Aha!" Moment)
- **Goal:** First successful sync within 24 hours of install.
- **Metric:** **Activation Rate** (% of installs that complete 1 sync).
- **Blockers:** OAuth failures, configuration complexity, permissions.

### Retention (Why they stay)
- **Goal:** Consistent daily usage by the dev team.
- **Metric:** **Day 30 Retention** (% of orgs still active after 30 days).
- **Health Check:** Error rate < 1% (if syncs fail, they leave).

### Revenue (How we make money)
- **Model:** Monthly Subscription (Starter/Pro).
- **Metric:** **MRR** (Monthly Recurring Revenue).

### Referral (How they tell others)
- **Loop:** "Powered by JiraFlow" badge on PRs (Viral Loop).
- **Metric:** K-factor (Viral Coefficient).

---

## 3. Current Focus: Activation & Reliability
**Stage:** Seed / Pre-PMF
**Priority:** Fix the leaky bucket before pouring in more leads.

**Immediate Actions:**
1. **Fix Reliability:** Ensure the Worker is 99.9% uptime (Heartbeat alerts are critical).
2. **Track Activation:** Dashboard showing "Time to First Sync".
3. **Outreach:** Cold email campaign to drive initial WAO.

## 4. Instrumentation
- **GA4:** Site traffic.
- **Database/Backend:** WAO, Sync Counts, Error Rates.
- **Stripe:** MRR, Churn.
